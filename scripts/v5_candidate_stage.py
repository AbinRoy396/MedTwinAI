"""Private research-only candidate staging with explicit selection and rollback."""

from hashlib import sha256
import json
import re
from pathlib import Path

from ai.model_artifacts import MAX_ARTIFACT_BYTES, verified_artifact


ROOT = Path(__file__).resolve().parents[1]
HEX = re.compile(r"[0-9a-f]{64}\Z")
VERSION = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}\Z")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def original_row(model_id):
    rows = json.loads((ROOT / "ai/evaluation/v5/model_registry.json").read_text(encoding="utf8"))
    if type(model_id) is not int or model_id not in range(1, 29):
        raise ValueError("invalid model lineage")
    row = rows[model_id-1]
    if row["id"] != model_id or not HEX.fullmatch(row["sha256"]):
        raise ValueError("invalid original registry")
    return row


def original_digest(model_id):
    return original_row(model_id)["sha256"]


class CandidateStage:
    """Never writes to the release directory or registers a runtime model."""

    def __init__(self, root):
        self.root = Path(root).resolve()
        if self.root.is_relative_to(ROOT):
            raise ValueError("candidate stage must be outside repository")
        self.root.mkdir(parents=True, exist_ok=True)

    def events(self):
        records = []
        previous = "0" * 64
        for number, path in enumerate(sorted(self.root.glob("[0-9]*.json")), 1):
            if path.name != f"{number:08}.json" or path.is_symlink():
                raise ValueError("candidate stage event sequence")
            event = json.loads(path.read_text(encoding="utf8"))
            identity = event.pop("event_sha256", None)
            if event.get("sequence") != number or event.get("previous_sha256") != previous or \
                    identity != sha256(canonical(event)).hexdigest():
                raise ValueError("candidate stage event integrity")
            event["event_sha256"] = identity
            records.append(event)
            previous = identity
        return records

    def state(self):
        registered, selected = {}, None
        for event in self.events():
            version = event["version"]
            if event["action"] == "register":
                if version in registered:
                    raise ValueError("candidate version reused")
                metadata = event["metadata"]
                if (not VERSION.fullmatch(version) or not HEX.fullmatch(event["candidate_sha256"]) or
                        set(metadata) != {"model_id", "original_sha256", "candidate_sha256",
                                          "features", "threshold", "preprocessing", "status",
                                          "clinical", "runtime_available"} or
                        metadata.get("original_sha256") !=
                        original_digest(metadata.get("model_id")) or
                        metadata.get("candidate_sha256") != event["candidate_sha256"] or
                        metadata.get("features") != original_row(metadata.get("model_id"))["features"] or
                        type(metadata.get("threshold")) not in (int, float) or
                        not 0 <= metadata["threshold"] <= 1 or
                        not isinstance(metadata.get("preprocessing"), str) or
                        not VERSION.fullmatch(metadata["preprocessing"]) or
                        metadata.get("clinical") is not False or
                        metadata.get("runtime_available") is not False or
                        metadata.get("status") != "experimental"):
                    raise ValueError("candidate registration mismatch")
                registered[version] = event["candidate_sha256"]
            elif event["action"] in ("select", "rollback"):
                if registered.get(version) != event["candidate_sha256"]:
                    raise ValueError("unregistered candidate selected")
                if event["previous_selection"] != selected:
                    raise ValueError("candidate history mismatch")
                if event["purpose"] != "offline_replay_only":
                    raise ValueError("runtime selection forbidden")
                selected = version
            else:
                raise ValueError("unknown candidate event")
        return dict(registered=registered, selected=selected,
                    head_sha256=self.events()[-1]["event_sha256"] if registered else "0" * 64,
                    runtime_available=False, clinical_approval=False)

    def _append(self, action, version, digest, **fields):
        history = self.events()
        event = dict(sequence=len(history)+1, previous_sha256=history[-1]["event_sha256"]
                     if history else "0"*64, action=action, version=version,
                     candidate_sha256=digest, **fields)
        event["event_sha256"] = sha256(canonical(event)).hexdigest()
        destination = self.root / f"{event['sequence']:08}.json"
        with destination.open("x", encoding="utf8") as output:
            json.dump(event, output, indent=2, allow_nan=False)
        return event["event_sha256"]

    def register(self, version, source, *, model_id, features, threshold, preprocessing):
        if not isinstance(version, str) or not VERSION.fullmatch(version):
            raise ValueError("invalid candidate version")
        if (not isinstance(features, list) or not features
                or any(type(field) is not str or not field or field.strip() != field for field in features)
                or len(set(features)) != len(features)
                or type(threshold) not in (int, float) or not 0 <= threshold <= 1
                or not isinstance(preprocessing, str) or not VERSION.fullmatch(preprocessing)):
            raise ValueError("invalid candidate metadata")
        original = original_row(model_id)
        if features != original["features"]:
            raise ValueError("candidate feature schema differs from original registry")
        lineage = original["sha256"]
        state = self.state()
        if version in state["registered"]:
            raise ValueError("candidate version reused")
        source = Path(source)
        if source.is_symlink():
            raise ValueError("private candidate source required")
        source = source.resolve(strict=True)
        if source.is_relative_to(ROOT):
            raise ValueError("private candidate source required")
        with source.open("rb") as file:
            data = file.read(MAX_ARTIFACT_BYTES+1)
        if not data or len(data) > MAX_ARTIFACT_BYTES:
            raise ValueError("candidate artifact size")
        digest = sha256(data).hexdigest()
        artifact = self.root / f"{digest}.bin"
        try:
            with artifact.open("xb") as output:
                output.write(data)
        except FileExistsError:
            verified_artifact(artifact, deployment_digest=digest)
        metadata = dict(model_id=model_id, original_sha256=lineage,
                        candidate_sha256=digest, features=features, threshold=float(threshold),
                        preprocessing=preprocessing, status="experimental",
                        clinical=False, runtime_available=False)
        return self._append("register", version, digest, metadata=metadata)

    def select(self, version):
        state = self.state()
        if version not in state["registered"]:
            raise ValueError("candidate version not registered")
        if state["selected"] == version:
            raise ValueError("candidate already selected")
        self._artifact(version, state)
        return self._append("select", version, state["registered"][version],
                            previous_selection=state["selected"], purpose="offline_replay_only")

    def rollback(self):
        history = self.events()
        state = self.state()
        if state["selected"] is None:
            raise ValueError("no research candidate selected")
        selections = [event for event in history if event["action"] in ("select", "rollback")]
        previous = selections[-1]["previous_selection"]
        if previous is None:
            raise ValueError("no previous candidate to restore")
        self._artifact(previous, state)
        return self._append("rollback", previous, state["registered"][previous],
                            previous_selection=state["selected"], purpose="offline_replay_only")

    def _artifact(self, version, state):
        digest = state["registered"][version]
        return verified_artifact(self.root / f"{digest}.bin", deployment_digest=digest)

    def selected_bytes(self):
        state = self.state()
        if state["selected"] is None:
            raise ValueError("no research candidate selected")
        return self._artifact(state["selected"], state).getvalue()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", required=True, type=Path)
    actions = parser.add_subparsers(dest="action", required=True)
    register = actions.add_parser("register")
    register.add_argument("--version", required=True)
    register.add_argument("--source", required=True, type=Path)
    register.add_argument("--model-id", required=True, type=int)
    register.add_argument("--threshold", required=True, type=float)
    register.add_argument("--preprocessing", required=True)
    select = actions.add_parser("select")
    select.add_argument("--version", required=True)
    actions.add_parser("rollback")
    actions.add_parser("status")
    args = parser.parse_args()
    stage = CandidateStage(args.stage)
    if args.action == "register":
        row = original_row(args.model_id)
        stage.register(args.version, args.source, model_id=args.model_id,
                       features=row["features"], threshold=args.threshold,
                       preprocessing=args.preprocessing)
    elif args.action == "select":
        stage.select(args.version)
    elif args.action == "rollback":
        stage.rollback()
    status = stage.state()
    print(json.dumps({"registered_versions": sorted(status["registered"]),
                      "selected_for_offline_replay": status["selected"],
                      "event_chain_sha256": status["head_sha256"],
                      "runtime_available": False, "clinical_approval": False}))
