"""Build the unvalidated heart demo and evaluate fixed public site holdouts."""

import argparse
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, confusion_matrix, roc_auc_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

MODELS = Path(__file__).resolve().parent / "models"
FEATURES = ["age", "sex", "cp", "trestbps", "chol", "fbs", "restecg"]
CATEGORICAL = ["sex", "cp", "fbs", "restecg"]
NUMERIC = [name for name in FEATURES if name not in CATEGORICAL]
COLUMNS = ["age", "sex", "cp", "trestbps", "chol", "fbs", "restecg", "thalach",
           "exang", "oldpeak", "slope", "ca", "thal", "target"]
SITES = ["cleveland", "hungarian", "switzerland", "va"]
BOOTSTRAP_REPLICATES = 1000
BOOTSTRAP_SEED = 42
MIN_CASES_PER_CLASS_FOR_INTERVAL = 5


def load_site(site, features=FEATURES):
    url = f"https://archive.ics.uci.edu/ml/machine-learning-databases/heart-disease/processed.{site}.data"
    with urlopen(url, timeout=30) as response:
        raw = response.read()
    frame = pd.read_csv(io.BytesIO(raw), names=COLUMNS, na_values="?")
    frame = frame.dropna(subset=["target"])[[*features, "target"]].copy()
    frame["target"] = (frame["target"] > 0).astype(int)
    frame["cp"] -= 1
    for name in ["trestbps", "chol"]:
        frame[name] = frame[name].mask(frame[name] == 0)
    return frame, {"url": url, "sha256": hashlib.sha256(raw).hexdigest()}


def evaluate(frame, probabilities):
    labels = frame["target"].to_numpy()
    calibration = []
    edges = np.linspace(0, 1, 6).round(1)
    for lower, upper in zip(edges[:-1], edges[1:]):
        in_bin = (probabilities >= lower) & (probabilities < upper if upper < 1 else probabilities <= 1)
        if in_bin.any():
            calibration.append({
                "lower": float(lower),
                "upper": float(upper),
                "n": int(in_bin.sum()),
                "mean_probability": float(probabilities[in_bin].mean()),
                "observed_fraction": float(labels[in_bin].mean()),
            })
    return {
        "n": len(frame),
        "positive": int(labels.sum()),
        "auc": float(roc_auc_score(labels, probabilities)) if np.unique(labels).size == 2 else None,
        "auc_ci_95": bootstrap_auc(labels, probabilities),
        "brier": float(brier_score_loss(labels, probabilities)) if len(frame) else None,
        "mean_probability": float(probabilities.mean()) if len(frame) else None,
        "observed_fraction": float(labels.mean()) if len(frame) else None,
        "calibration_bins": calibration,
        "confusion_matrix_at_0_5": confusion_matrix(labels, probabilities >= 0.5, labels=[0, 1]).tolist(),
    }


def bootstrap_auc(labels, probabilities):
    negative = np.flatnonzero(labels == 0)
    positive = np.flatnonzero(labels == 1)
    if min(len(negative), len(positive)) < MIN_CASES_PER_CLASS_FOR_INTERVAL:
        return None
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    estimates = []
    for _ in range(BOOTSTRAP_REPLICATES):
        sample = np.concatenate([
            rng.choice(negative, size=len(negative), replace=True),
            rng.choice(positive, size=len(positive), replace=True),
        ])
        estimates.append(roc_auc_score(labels[sample], probabilities[sample]))
    return np.quantile(estimates, [0.025, 0.975]).tolist()


def build_pipeline(numeric=NUMERIC, categorical=CATEGORICAL):
    preprocessing = ColumnTransformer([
        ("numeric", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()), numeric),
        ("categorical", make_pipeline(SimpleImputer(strategy="most_frequent"),
                                      OneHotEncoder(handle_unknown="ignore")), categorical),
    ])
    return make_pipeline(preprocessing, LogisticRegression())


def exclude_training_matches(frame, train):
    overlaps = frame.merge(train[FEATURES], on=FEATURES, how="left", indicator=True)["_merge"] == "both"
    return frame.loc[~overlaps.to_numpy()], int(overlaps.sum())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report-only", action="store_true", help="Regenerate metrics without replacing the demo artifact.")
    args = parser.parse_args()
    train, source = load_site("cleveland")
    if train.duplicated(FEATURES).any():
        raise ValueError("Cleveland feature duplicates require grouped splitting before fitting.")
    pipeline = build_pipeline()
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    internal = cross_val_predict(pipeline, train[FEATURES], train["target"], cv=cv, method="predict_proba")[:, 1]
    pipeline.fit(train[FEATURES], train["target"])
    report = {"sklearn_version": sklearn.__version__, "features": FEATURES,
              "auc_intervals": {"method": "stratified row bootstrap on fixed predictions",
                                "replicates": BOOTSTRAP_REPLICATES, "seed": BOOTSTRAP_SEED,
                                "minimum_cases_per_class": MIN_CASES_PER_CLASS_FOR_INTERVAL},
              "cleveland": {**source, **evaluate(train, internal)}, "site_holdouts": {}}
    for site in SITES[1:]:
        frame, source = load_site(site)
        frame, excluded = exclude_training_matches(frame, train)
        probabilities = pipeline.predict_proba(frame[FEATURES])[:, 1] if len(frame) else np.array([])
        report["site_holdouts"][site] = {
            **source, **evaluate(frame, probabilities), "exact_training_feature_matches_excluded": excluded,
            "missing_inputs": {name: int(frame[name].isna().sum()) for name in FEATURES},
            "sex_subgroups": {
                str(int(sex)): evaluate(frame.loc[frame["sex"] == sex], probabilities[frame["sex"].eq(sex)])
                for sex in sorted(frame["sex"].dropna().unique())
            },
        }
    if not args.report_only:
        reference = {name: float(train[name].mode().iloc[0] if name in CATEGORICAL else train[name].median())
                     for name in FEATURES}
        joblib.dump({"model": pipeline, "feature_names": FEATURES, "reference": reference},
                    MODELS / "heart_disease_benchmark.joblib", compress=3)
    (MODELS / "heart_disease_benchmark_metrics.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
