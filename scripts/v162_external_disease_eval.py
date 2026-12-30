"""Evaluate the exact synthetic release disease artifacts on public labeled cohorts.

This is an external benchmark only. The script never fits, thresholds, or modifies
the saved release artifacts. Local sources are required so their checksums are recorded.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import joblib
import numpy as np
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
                             confusion_matrix, f1_score, precision_score, roc_auc_score)

from ai.train_public_diseases import diabetes, kidney, liver

ROOT = Path(__file__).resolve().parents[1]


def evaluate(name, loader, artifact, source_path):
    frame, source, _ = loader(local=source_path)
    y = frame.pop("target").astype(int).to_numpy()
    obj = joblib.load(ROOT / "ai/models" / artifact)
    features = obj["feature_names"]
    if list(frame.columns) != list(features):
        raise ValueError(f"{name}: incompatible feature order {list(frame.columns)} != {features}")
    x = obj["scaler"].transform(obj["imputer"].transform(frame.to_numpy(dtype=float)))
    model = obj["model"]
    prob = model.predict_proba(x)[:, 1]
    pred = prob >= 0.5
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel().tolist()
    rng = np.random.default_rng(162)
    ci = {k: [] for k in ("accuracy", "sensitivity", "specificity", "roc_auc", "pr_auc", "brier")}
    # Class-stratified bootstrap keeps both classes represented in every replicate.
    indexes = [np.flatnonzero(y == c) for c in (0, 1)]
    for _ in range(2000):
        ix = np.concatenate([rng.choice(v, len(v), replace=True) for v in indexes])
        yt, pp, yh = y[ix], prob[ix], pred[ix]
        tn1, fp1, fn1, tp1 = confusion_matrix(yt, yh, labels=[0, 1]).ravel()
        vals = {"accuracy": accuracy_score(yt, yh), "sensitivity": tp1/(tp1+fn1),
                "specificity": tn1/(tn1+fp1), "roc_auc": roc_auc_score(yt, pp),
                "pr_auc": average_precision_score(yt, pp), "brier": brier_score_loss(yt, pp)}
        for k, v in vals.items(): ci[k].append(float(v))
    digest = hashlib.sha256((ROOT / "ai/models" / artifact).read_bytes()).hexdigest()
    accuracy = float(accuracy_score(y, pred))
    auroc = float(roc_auc_score(y, prob))
    performance_status = "FAIL" if (accuracy <= max(np.mean(y), 1-np.mean(y)) or auroc <= 0.5 or tp == 0 or tn == 0) else "PASS"
    return {
        "model_id": f"release:{artifact}", "artifact": f"ai/models/{artifact}",
        "artifact_sha256": digest, "dataset": source["url"], "dataset_sha256": source["sha256"],
        "target_definition": {"ckd_model.joblib": "UCI CKD class=ckd",
                              "diabetes_model.joblib": "OpenML Pima tested_positive",
                              "liver_disease_model.joblib": "UCI ILPD Selector=1"}[artifact],
        "feature_names": features, "test_samples": len(y), "positive_cases": int(y.sum()),
        "threshold": 0.5, "accuracy": accuracy,
        "balanced_accuracy": float((tp/(tp+fn)+tn/(tn+fp))/2),
        "sensitivity": float(tp/(tp+fn)), "specificity": float(tn/(tn+fp)),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "f1": float(f1_score(y, pred, zero_division=0)), "roc_auc": auroc,
        "pr_auc": float(average_precision_score(y, prob)), "brier": float(brier_score_loss(y, prob)),
        "confusion_matrix": [[tn, fp], [fn, tp]],
        "majority_baseline_accuracy": float(max(np.mean(y), 1-np.mean(y))),
        "ci95_percentile_class_stratified_bootstrap_2000": {
            k: [float(x) for x in np.quantile(v, [0.025, 0.975])] for k, v in ci.items()},
        "evidence_route": "NEW INDEPENDENT EVALUATION",
        "predictive_evaluation": "EVALUATED",
        "performance_status": performance_status,
        "validation": performance_status,
        "limitations": "External benchmark of the exact persisted synthetic-trained artifact; not historical holdout reproduction or clinical validation. Cohort-specific labels and populations limit generalization. No threshold tuning was performed.",
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--phase19-data", type=Path, default=Path("D:/MedTwinAI-phase19/data"))
    p.add_argument("--uci-cache", type=Path, default=Path("C:/Users/abinr/AppData/Local/Temp/medtwin-eval-sources"))
    p.add_argument("--output", type=Path, default=ROOT/"ai/evaluation/v162_external_disease_results.json")
    a = p.parse_args()
    rows = [evaluate("ckd", kidney, "ckd_model.joblib", a.phase19_data/"ckd.csv"),
            evaluate("diabetes", diabetes, "diabetes_model.joblib", a.uci_cache/"diabetes.arff"),
            evaluate("liver", liver, "liver_disease_model.joblib", a.phase19_data/"ilpd.csv")]
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(rows, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(json.dumps(rows, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
