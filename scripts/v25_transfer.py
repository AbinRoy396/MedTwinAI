"""Offline only. One frozen score per model per externally reconciled patient."""

from pathlib import Path
import json
import numpy as np
from scripts.v24_vindr import decode, ROOT
from scripts.v170_stats import summary
from scripts.v167_policy import assess

LOCK = json.loads(
    (
        Path(__file__).resolve().parents[1] / "ai/evaluation/v24/transfer_lock.json"
    ).read_text()
)


def oriented(ds):
    if tuple(getattr(ds, "PatientOrientation", ())) != ("L", "F"):
        raise ValueError("unverified orientation")
    if getattr(ds, "PresentationLUTShape", "IDENTITY") != "IDENTITY":
        raise ValueError("presentation transform")
    if float(getattr(ds, "RescaleSlope", 1)) <= 0:
        raise ValueError("invalid modality slope")
    return decode(ds)


def evaluate(bundle):
    if bundle["lock"] != LOCK or any(
        bundle.get(k) is not True
        for k in (
            "authorization",
            "linkage_verified",
            "reference_verified",
            "transform_verified",
            "duplicate_review",
            "training_exclusion_verified",
        )
    ):
        raise ValueError("evidence gate")
    rows = bundle["eligible"]
    keys = set()
    images = set()
    prior = set(bundle["previous_subjects"])
    if not prior:
        raise ValueError("absent reference roster")
    labels = []
    for row in rows:
        subject = row["subject"]
        image = row["image"]
        if any(
            type(s) != str or not s.strip() or s.strip() != s
            for s in (subject, image, row["review"])
        ):
            raise ValueError("invalid key")
        if subject == image or subject in prior or subject in keys or image in images:
            raise ValueError("unknown linkage or overlap")
        keys.add(subject)
        images.add(image)
        if row["reference"] not in ("pneumonia", "verified_absent"):
            raise ValueError("indeterminate outcome")
        labels.append(int(row["reference"] == "pneumonia"))
    y = np.asarray(labels)
    if (
        sum(y) < 139
        or len(y) - sum(y) < 350
        or not len(y) <= bundle["screened"] <= 1397
    ):
        raise ValueError("sample size")
    report = {
        "coverage": len(y) / bundle["screened"],
        "independent_decision": "REQUIRES_REVIEW",
    }
    for name, lock in LOCK.items():
        values = [r["scores"][name] for r in rows]
        if any(
            type(v) not in (int, float) or not np.isfinite(v) or not 0 <= v <= 1
            for v in values
        ):
            raise ValueError("invalid score")
        m = summary(y, np.asarray(values), lock["threshold"], np.arange(len(y)))
        report[name] = dict(
            metrics=m, screen_failures=assess(16 if name == "16" else 25, m)
        )
    return report


if __name__ == "__main__":
    try:
        if ROOT.resolve() != ROOT:
            raise ValueError()
        src = ROOT / "reviewed.json"
        if src.is_symlink() or src.stat().st_nlink != 1:
            raise ValueError()
        with (ROOT / "evaluation.started").open("x") as marker:
            marker.write("One analysis attempt. Preserve failures.")
        result = evaluate(json.loads(src.read_text(encoding="utf8")))
        with (ROOT / "aggregates.json").open("x") as out:
            json.dump(result, out, indent=2, allow_nan=False)
    except Exception:
        raise SystemExit("Analysis stopped. Preserve the attempt for local review.")
