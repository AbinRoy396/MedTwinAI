"""Train a reproducible, research-only digital-twin baseline.

The saved artifact retains feature order and evaluation metadata. It is not a
personalized or clinically validated model.
"""
from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone

from digital_twin.pipeline import DEFAULT_FEATURES


def load_dataset(csv_path):
    import pandas as pd
    if not os.path.exists(csv_path):
        print("Dataset not found:", csv_path)
        return None
    return pd.read_csv(csv_path)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cohort-csv", default="ai/data/real_cohort/train.csv")
    parser.add_argument("--out-model", default="ai/models/digital_twin_global.pkl")
    parser.add_argument("--metrics-out", default="ai/models/digital_twin_metrics.json")
    parser.add_argument("--label-column", default="label")
    parser.add_argument("--patient-id-column", default="patient_id")
    args = parser.parse_args()

    df = load_dataset(args.cohort_csv)
    if df is None:
        return
    if args.label_column not in df.columns:
        print(f"Expecting a '{args.label_column}' column for training target")
        return
    try:
        import joblib
        from sklearn.linear_model import LogisticRegression
        from sklearn.metrics import accuracy_score, brier_score_loss, roc_auc_score
        from sklearn.model_selection import GroupShuffleSplit, train_test_split
    except ImportError:
        print("Install pandas, scikit-learn and joblib to train the baseline.")
        return

    numeric_columns = set(df.select_dtypes(include=["number"]).columns)
    feature_names = [name for name in DEFAULT_FEATURES if name in numeric_columns]
    if not feature_names:
        print("No supported numeric features found; map the cohort to patient_schema.yaml first.")
        return
    X = df[feature_names].fillna(0).values
    y = df[args.label_column].values
    if len(set(y)) < 2:
        print("Training requires at least two label classes.")
        return

    if args.patient_id_column in df.columns:
        splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
        train_idx, val_idx = next(splitter.split(X, y, groups=df[args.patient_id_column]))
    else:
        train_idx, val_idx = train_test_split(range(len(y)), test_size=0.2, random_state=42, stratify=y)
    X_train, X_val, y_train, y_val = X[train_idx], X[val_idx], y[train_idx], y[val_idx]

    model = LogisticRegression(max_iter=500, class_weight="balanced", random_state=42)
    model.fit(X_train, y_train)
    probabilities = model.predict_proba(X_val)[:, -1]
    metrics = {"accuracy": float(accuracy_score(y_val, model.predict(X_val))), "n_train": int(len(y_train)), "n_validation": int(len(y_val))}
    if len(set(y_val)) == 2:
        metrics["roc_auc"] = float(roc_auc_score(y_val, probabilities))
        metrics["brier_score"] = float(brier_score_loss(y_val, probabilities))

    artifact = {"model": model, "feature_names": feature_names, "model_version": "digital-twin-baseline-1", "metrics": metrics, "trained_at": datetime.now(timezone.utc).isoformat(), "clinical_use": "research_only_not_for_diagnosis_or_treatment"}
    for output in (args.out_model, args.metrics_out):
        directory = os.path.dirname(output)
        if directory:
            os.makedirs(directory, exist_ok=True)
    joblib.dump(artifact, args.out_model)
    with open(args.metrics_out, "w", encoding="utf-8") as metrics_file:
        json.dump({**metrics, "feature_names": feature_names, "clinical_use": artifact["clinical_use"]}, metrics_file, indent=2)
    print("Validation metrics:", json.dumps(metrics, indent=2))
    print("Saved research baseline to", args.out_model)


if __name__ == "__main__":
    main()
