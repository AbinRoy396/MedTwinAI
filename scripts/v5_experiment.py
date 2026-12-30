"""Private, relocatable V5 development-refit receipts. Never stores source rows."""

from hashlib import sha256
import json
import os
import platform
import re
import subprocess

import joblib
import numpy
import pandas
import sklearn


SCHEMA = "medtwin.v5.development-refit.v1"
ROLES = ("artifact", "receipt", "study", "source")
CODE = ("scripts/v5_candidate.py", "scripts/v5_experiment.py",
        "scripts/v5_study.py", "scripts/v5_split_contract.py",
        "ai/train_public_diseases.py")
FIELDS = {"schema", "files", "config", "source_commit", "code_sha256",
          "environment", "dataset", "partition", "original_model", "candidate",
          "performance", "training_seconds", "replay_probe_sha256", "acceptance"}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def git_revision(root):
    injected = os.getenv("MEDTWIN_SOURCE_COMMIT")
    if injected is not None:
        if not re.fullmatch(r"[0-9a-f]{40}", injected):
            raise ValueError("invalid source commit")
        return injected
    return subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=root, text=True, stderr=subprocess.DEVNULL
    ).strip()


def code_hashes(root):
    return {name: digest(root / name) for name in CODE}


def environment():
    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "processor": platform.processor(),
        "machine": platform.machine(),
        "numpy": numpy.__version__,
        "pandas": pandas.__version__,
        "scikit_learn": sklearn.__version__,
        "joblib": joblib.__version__,
    }


def configuration():
    return {
        "task": "diabetes", "model_id": 4,
        "split": {"stratified_holdout_fraction": 0.25, "seed": 42,
                  "duplicate_profile_exclusion": True, "holdout_evaluated": False},
        "selection": {"folds": 4, "seed": 501, "criterion": "out_of_fold_brier",
                      "cutoff": "minimum_site_margin"},
        "candidates": [
            {"algorithm": "LogisticRegression", "C": 0.25, "max_iter": 1000},
            {"algorithm": "HistGradientBoostingClassifier", "max_leaf_nodes": 5,
             "l2_regularization": 5, "max_iter": 80, "learning_rate": 0.05,
             "early_stopping": False, "seed": 502},
        ],
        "preprocessing": "fold-local median imputer then RobustScaler",
        "threadpool_limit": 1,
    }


def create(paths, summary, seconds, original, probe_sha, root):
    """Only hashes, schema, aggregate performance and environment leave the private bundle."""
    if set(paths) != set(ROLES) or not all(paths[k].is_file() for k in ROLES):
        raise ValueError("incomplete experiment inputs")
    if seconds < 0 or not numpy.isfinite(seconds):
        raise ValueError("training duration")
    files = {role: digest(paths[role]) for role in ROLES}
    if files["artifact"] != summary["sha256"] or files["source"] != summary["source"]:
        raise ValueError("experiment digest mismatch")
    if not isinstance(original.get("sha256"), str) or len(original["sha256"]) != 64:
        raise ValueError("original lineage")
    record = {
        "schema": SCHEMA, "files": files, "config": configuration(),
        "source_commit": git_revision(root), "code_sha256": code_hashes(root),
        "environment": environment(),
        "dataset": {"source_sha256": files["source"], "study_sha256": files["study"],
                    "version": "content-addressed"},
        "partition": {"kind": "development-train", "heldout_evaluated": False,
                      "training_rows": summary["n"]},
        "original_model": {"id": 4, "sha256": original["sha256"]},
        "candidate": {"sha256": files["artifact"], "role": "research-only",
                      "registration": "private-candidate", "runtime_available": False},
        "performance": {"inner_brier": summary["inner_brier"],
                        "margin": summary["margin"], "cutoff": summary["cutoff"],
                        "selected_model": summary["model"],
                        "independent_evaluation": None},
        "training_seconds": seconds, "replay_probe_sha256": probe_sha,
        "acceptance": {"development_refit": "RECORDED",
                       "independent_validation": "NOT_EVALUATED",
                       "clinical_use": "WITHHELD"},
    }
    record["experiment_id"] = sha256(canonical(record)).hexdigest()
    return record


def verify(record_path, paths, root, *, replay=True):
    """Require explicit relocated role paths; reject mutated or incomplete receipts."""
    record = json.loads(record_path.read_text(encoding="utf8"))
    identity = record.pop("experiment_id", None)
    if not isinstance(identity, str) or identity != sha256(canonical(record)).hexdigest():
        raise ValueError("experiment identity")
    if record.get("schema") != SCHEMA or set(paths) != set(ROLES) or set(record) != FIELDS:
        raise ValueError("experiment schema")
    if set(record.get("files", {})) != set(ROLES):
        raise ValueError("incomplete experiment files")
    if record.get("config") != configuration():
        raise ValueError("incompatible training configuration")
    revision = record.get("source_commit")
    if not isinstance(revision, str) or len(revision) != 40:
        raise ValueError("source commit identity")
    if os.getenv("MEDTWIN_SOURCE_COMMIT") is not None:
        if revision != git_revision(root):
            raise ValueError("source commit mismatch")
    else:
        try:
            subprocess.check_call(["git", "cat-file", "-e", f"{revision}^{{commit}}"],
                                  cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except (OSError, subprocess.CalledProcessError) as error:
            raise ValueError("source commit missing") from error
    if record.get("code_sha256") != code_hashes(root):
        raise ValueError("source code mismatch")
    if record.get("environment") != environment():
        raise ValueError("dependency or hardware mismatch")
    for role in ROLES:
        if not paths[role].is_file() or digest(paths[role]) != record["files"][role]:
            raise ValueError(f"{role} digest mismatch or missing file")
    if (record.get("dataset") != {"source_sha256": record["files"]["source"],
                                   "study_sha256": record["files"]["study"],
                                   "version": "content-addressed"}
            or record.get("partition", {}).get("kind") != "development-train"
            or record["partition"].get("heldout_evaluated") is not False
            or record.get("original_model", {}).get("id") != 4
            or record.get("candidate", {}).get("sha256") != record["files"]["artifact"]
            or record["candidate"].get("registration") != "private-candidate"
            or not isinstance(record.get("training_seconds"), (int, float))
            or not numpy.isfinite(record["training_seconds"])
            or record["training_seconds"] < 0):
        raise ValueError("incompatible experiment metadata")
    originals = json.loads((root / "ai/evaluation/v5/model_registry.json").read_text(encoding="utf8"))
    original = next(row for row in originals if row["id"] == 4)
    if record["original_model"]["sha256"] != original["sha256"]:
        raise ValueError("original lineage mismatch")
    summary = json.loads(paths["receipt"].read_text(encoding="utf8"))
    study = json.loads(paths["study"].read_text(encoding="utf8"))
    if (study.get("source") != record["files"]["source"]
            or summary.get("sha256") != record["files"]["artifact"]
            or summary.get("source") != record["files"]["source"]
            or summary.get("n") != record["partition"]["training_rows"]
            or {"inner_brier": summary.get("inner_brier"),
                "margin": summary.get("margin"), "cutoff": summary.get("cutoff"),
                "selected_model": summary.get("model"),
                "independent_evaluation": None} != record["performance"]):
        raise ValueError("incompatible study or result")
    if (record["acceptance"] != {"development_refit": "RECORDED",
                                  "independent_validation": "NOT_EVALUATED",
                                  "clinical_use": "WITHHELD"}
            or record["candidate"]["role"] != "research-only"
            or record["candidate"]["runtime_available"] is not False):
        raise ValueError("acceptance or candidate registration")
    if replay:
        # Loading is limited to privately created artifacts supplied by the operator.
        from io import BytesIO
        from scripts.v5_candidate import local_development, profile_keys
        from scripts.v5_study import fit_selected
        from threadpoolctl import threadpool_limits
        source, cols, train, holdout = local_development(paths["source"], record["files"]["source"])
        if (study.get("failures") or cols != study.get("features") or
                profile_keys(train[cols]) & profile_keys(holdout[cols])):
            raise ValueError("data contract")
        x = train[cols].astype(float)
        y = train.target.to_numpy()
        groups = pandas.util.hash_pandas_object(train[cols], index=False).to_numpy()
        with threadpool_limits(1):
            fitted, meta = fit_selected(x, y, groups, numpy.arange(len(y)), 4)
        probe = pandas.DataFrame(numpy.zeros((2, len(cols))), columns=cols)
        probe.iloc[1, :] = numpy.nan
        observed = sha256(fitted.predict_proba(probe).tobytes()).hexdigest()
        saved = joblib.load(BytesIO(paths["artifact"].read_bytes()))
        saved_probe = sha256(saved["pipeline"].predict_proba(probe).tobytes()).hexdigest()
        if (observed != saved_probe or observed != record["replay_probe_sha256"]
                or saved["threshold"] != meta["cutoff"]
                or saved["features"] != cols or not saved["research_only"]
                or any(meta[k] != summary[k] for k in ("model", "cutoff", "margin", "inner_brier"))):
            raise ValueError("replay result mismatch")
    record["experiment_id"] = identity
    return record


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", type=Path, required=True)
    for role in ROLES:
        parser.add_argument("--" + role, type=Path, required=True)
    args = parser.parse_args()
    bundle = {role: getattr(args, role) for role in ROLES}
    result = verify(args.verify, bundle, Path(__file__).resolve().parents[1])
    print(json.dumps({"experiment_id": result["experiment_id"], "verified": True,
                      "independent_validation": "NOT_EVALUATED"}))
