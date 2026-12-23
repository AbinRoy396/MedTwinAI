"""Offline exposure review. Publish counts only, never case keys or labels."""

from pathlib import Path
import hashlib
import json
import re
import numpy as np
from scripts.v167_policy import assess
from scripts.v170_dataset_exposure import build_registry

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "ai/evaluation"
FIELDS = (
    "patient",
    "encounter",
    "study",
    "record_sha256",
    "waveform_sha256",
    "image_sha256",
)
REQUEST = {
    6: ("training_exclusions", "lead_order", "sampling_rate", "scp_adjudication"),
    7: (
        "aligned_ecg",
        "aligned_cxr",
        "aligned_tabular",
        "modality_mask",
        "reference_outcome",
    ),
    12: (
        "dose",
        "exposure_start",
        "denominator",
        "event_or_control",
        "severity_review",
    ),
    13: ("drug_pair", "coexposure_start", "coexposure_end", "independent_severity"),
    14: ("treatment_start", "dose", "baseline", "response", "followup", "censoring"),
    15: ("presentation_time", "presentation_features", "reference_pneumonia"),
    17: (
        "observation_window",
        "availability_times",
        "verified_onset_definition",
        "prediction_horizon",
        "followup",
    ),
    18: (
        "stroke_free_baseline",
        "incident_event_review",
        "followup",
        "censoring",
        "prediction_horizon",
    ),
}


def read(path):
    return json.loads((BASE / path).read_text(encoding="utf-8-sig"))


def overlap(left, right):
    out = {}
    for key in FIELDS:
        sets = []
        for rows in (left, right):
            vals = [r.get(key) for r in rows]
            if not vals or not all(
                isinstance(v, str) and re.fullmatch("[0-9a-f]{64}", v) for v in vals
            ):
                break
            sets.append(set(vals))
        out[key] = len(sets[0] & sets[1]) if len(sets) == 2 else None
    return out


def review_manifest(model, manifest, prior):
    """Intake only. Project-specific field definitions still require human review."""
    contract = read("v170/replay.json")[str(model)]
    if (
        manifest.get("features") != contract["features"]
        or manifest.get("labels") != contract["labels"]
    ):
        raise ValueError("contract mismatch")
    for key in ("authorized", "endpoint_reviewed", "linkage_verified", "frozen"):
        if manifest.get(key) is not True:
            raise ValueError(key)
    for key in REQUEST[model]:
        ref = manifest.get(key)
        if not isinstance(ref, str) or not ref.strip():
            raise ValueError(key)
    rows = manifest["records"]
    checks = overlap(prior, rows)
    required = ["patient", "record_sha256"]
    if model in (6, 7):
        required += ["study", "waveform_sha256"]
    if model == 7:
        required += ["encounter", "image_sha256"]
    if any(checks[k] != 0 for k in required) or any(checks.values()):
        raise ValueError("unresolved or overlapping keys")
    return dict(overlap=checks, confirmation_authorized=False, review_required=True)


def near(left, right):
    # Screen coarse 7x7 block means, then verify at full 28x28 resolution.
    def encode(x):
        x = x.reshape(-1, 28, 28).astype(float)
        return x, x.reshape(-1, 7, 4, 7, 4).mean((2, 4)).reshape(len(x), 49)

    a, u = encode(left)
    b, v = encode(right)
    count = 0
    for i, row in enumerate(v):
        ids = np.flatnonzero(np.mean((u - row) ** 2, axis=1) <= 4.00001)
        mse = np.mean((a[ids] - b[i]) ** 2, axis=(1, 2))
        count += int(((mse > 0) & (mse <= 4)).any())
    return count


def run():
    d = read("v170/replay.json")
    provenance = read("v169/dataset_provenance.json")
    registry = build_registry(read("v169/decisions.json"), provenance)
    stats = read("v170/statistics.json")
    audit = {}
    for k in ("2", "5", "8", "16", "22", "24"):
        r = d[k]
        p = provenance[k]
        a = stats[k]
        if (
            not r["loaded"]
            or not r["prediction_sha256"]
            or a["n"] != p["partitions"]["test"]["n"]
            or assess(int(k), a)
        ):
            raise ValueError(k)
        audit[k] = dict(
            source=p,
            artifact=r["sha256"],
            features=r["features"],
            labels=r["labels"],
            threshold=a["threshold"],
            replayed_decisions=r["prediction_sha256"],
            observation_count=a["n"],
            external="BLOCKED",
            performance="PASS",
            evidence="v170 replay",
        )
    path = Path("D:/MedTwinAI-phase19/data/pneumoniamnist.npz")
    if hashlib.sha256(path.read_bytes()).hexdigest() != d["16"]["dataset_sha256"]:
        raise ValueError("imaging source")
    x = np.load(path)
    duplicates = {
        a + "_" + b: near(x[a + "_images"], x[b + "_images"])
        for a, b in [("train", "val"), ("train", "test"), ("val", "test")]
    }
    mirrors = {}
    for k, r in d.items():
        h = r.get("dataset_sha256")
        if k in ("20", "21"):
            if (
                h
                != hashlib.sha256(
                    Path("D:/MedTwinAI-v15/inputs.json").read_bytes()
                ).hexdigest()
            ):
                raise ValueError("shared input manifest drift")
            continue
        if isinstance(h, list):
            for digest in h:
                mirrors.setdefault(digest, []).append(k)
            continue
        if isinstance(h, str) and re.fullmatch("[a-f0-9]{64}", h):
            mirrors.setdefault(h, []).append(k)
    evidence = {}
    for folder in sorted(BASE.glob("v16*")) + [BASE / "v170"]:
        for f in sorted(folder.glob("*.json")):
            evidence[f.relative_to(ROOT).as_posix()] = hashlib.sha256(
                f.read_bytes()
            ).hexdigest()
    out = BASE / "v2"
    out.mkdir(exist_ok=True)
    (out / "data.json").write_text(
        json.dumps(
            dict(
                qualifiers=audit,
                registry=registry,
                source_hash_groups=mirrors,
                shared_manifest_only={"20,21": d["20"]["dataset_sha256"]},
                prior_evidence_files=evidence,
                required_documents=REQUEST,
                near_duplicate_right_images=duplicates,
            ),
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    run()
