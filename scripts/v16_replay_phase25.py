"""Independently replay the two original Phase 25 research checkpoints."""
from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, average_precision_score, balanced_accuracy_score,
                             confusion_matrix, f1_score, precision_score, recall_score, roc_auc_score)
from threadpoolctl import threadpool_limits

from scripts.phase25_train_sepsis import combine, load_records
from scripts.phase25_train_stroke_status import joined, partitions


def metrics(y, scores, threshold):
    pred = scores >= threshold
    tn, fp, fn, tp = map(int, confusion_matrix(y, pred, labels=[0, 1]).ravel())
    return {"n": len(y), "positive_count": int(np.sum(y)), "accuracy": float(accuracy_score(y, pred)),
            "balanced_accuracy": float(balanced_accuracy_score(y, pred)),
            "precision": float(precision_score(y, pred, zero_division=0)),
            "sensitivity": float(recall_score(y, pred, zero_division=0)),
            "specificity": tn/(tn+fp), "f1": float(f1_score(y, pred, zero_division=0)),
            "roc_auc": float(roc_auc_score(y, scores)), "pr_auc": float(average_precision_score(y, scores)),
            "confusion_matrix": [[tn, fp], [fn, tp]]}


def verify_stroke(root):
    artifact = root / "artifacts/stroke_status/stroke_status_research_v1.joblib"
    report = json.loads((root / "metrics/stroke-status.json").read_text())
    payload = joblib.load(artifact)
    frame, _ = joined(root)
    splits, _ = partitions(frame)
    test = frame.iloc[splits["test"]]
    replay = np.load(artifact.with_name("replay.npz"), allow_pickle=False)
    expected = replay["expected"]
    x = pd.DataFrame(replay["inputs"], columns=payload["feature_order"])
    with threadpool_limits(limits=2):
        fresh = payload["model"].predict_proba(x)[:, 1]
    np.testing.assert_allclose(fresh, expected, rtol=0, atol=1e-12)
    y = test["target"].to_numpy(dtype=int)
    return {"model": payload["version"], "artifact_sha256": sha256(artifact.read_bytes()).hexdigest(),
            "dataset": "NHANES 2017-2018; self-reported prior stroke status",
            "dataset_sha256": sha256((root / "manifests/stroke-status-files.json").read_bytes()).hexdigest(),
            "test_count": len(y), "stored_replay_match": True,
            "metrics": metrics(y, fresh, payload["threshold"]), "threshold": payload["threshold"],
            "recorded_metrics": report["held_out"]}


def verify_sepsis(root):
    artifact = root / "artifacts/sepsis/sepsis_research_v1.joblib"
    report = json.loads((root / "metrics/sepsis.json").read_text())
    payload = joblib.load(artifact)
    rows, _ = load_records(root)
    split_manifest = json.loads((root / "manifests/sepsis-splits.json").read_text())
    by_patient = {r.patient: r for r in rows}
    if set(by_patient) != set(split_manifest["test"]) | set(split_manifest["train"]) | set(split_manifest["validation"]):
        raise ValueError("Sepsis split manifest does not cover each parsed patient exactly once")
    test_rows = [by_patient[key] for key in split_manifest["test"]]
    x, y = combine(test_rows)
    replay = np.load(artifact.with_name("replay.npz"), allow_pickle=False)
    with threadpool_limits(limits=2):
        fresh = payload["model"].predict_proba(replay["inputs"])[:, 1]
    np.testing.assert_allclose(fresh, replay["expected"], rtol=0, atol=1e-12)
    if not np.array_equal(y, np.concatenate([r.target for r in test_rows])) or len(y) != len(fresh):
        raise ValueError("Sepsis patient holdout row order or labels mismatch")
    return {"model": payload["version"], "artifact_sha256": sha256(artifact.read_bytes()).hexdigest(),
            "dataset": "PhysioNet/CinC Challenge 2019; public subset; patient-level test split",
            "dataset_sha256": sha256((root / "manifests/sepsis-files.json").read_bytes()).hexdigest(),
            "test_count": len(y), "positive_count": int(y.sum()), "stored_replay_match": True,
            "metrics": metrics(y, fresh, payload["threshold"]), "threshold": payload["threshold"],
            "recorded_metrics": report["held_out"],
            "limitations": "The test split contains 15 patients and 140 positive hourly labels; precision intervals are wide.",
            "patient_groups": len(test_rows)}


def main(root: Path, output: Path):
    result = {"validation_only": True, "training_performed": False,
              "models": [verify_stroke(root), verify_sepsis(root)]}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--research-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, default=Path("ai/evaluation/v16_phase25_replay.json"))
    args = parser.parse_args()
    main(args.research_root, args.output)
