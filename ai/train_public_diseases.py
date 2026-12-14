"""Train public research benchmarks for diabetes, CKD, liver disease and pneumonia."""

import hashlib
import io
import json
from http.client import IncompleteRead
from urllib.error import URLError
from urllib.request import urlopen

import joblib
import numpy as np
import pandas as pd
from scipy.io import arff
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, brier_score_loss, confusion_matrix, f1_score, precision_score,
    recall_score, roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split

from ai.diseases.feature_schemas import CKDFeatures, DiabetesFeatures, LiverDiseaseFeatures
from ai.train_heart_benchmark import MODELS, build_pipeline
from ai.evaluation_reporting import write_public_reports

PIMA_URL = "https://openml.org/data/v1/download/37/diabetes.arff"
CKD_URL = "https://archive.ics.uci.edu/static/public/336/data.csv"
LIVER_URL = "https://archive.ics.uci.edu/static/public/225/data.csv"
PNEUMONIA_URL = "https://zenodo.org/records/10519652/files/pneumoniamnist.npz?download=1"


def download(url):
    for attempt in range(3):
        try:
            with urlopen(url, timeout=90) as response:
                data = response.read()
        except (IncompleteRead, URLError, TimeoutError):
            if attempt == 2:
                raise
        else:
            return data, {"url": url, "sha256": hashlib.sha256(data).hexdigest()}


def diabetes(*, local=None):
    raw, source = _benchmark_bytes(PIMA_URL, local)
    records, _ = arff.loadarff(io.StringIO(raw.decode()))
    frame = pd.DataFrame(records)
    frame.columns = [*DiabetesFeatures.model_fields, "target"]
    frame["target"] = frame["target"].map({b"tested_positive": 1, b"tested_negative": 0})
    columns = ["glucose", "blood_pressure", "skin_thickness", "insulin", "bmi"]
    frame[columns] = frame[columns].replace(0, np.nan)
    return frame, source, []


def _benchmark_bytes(url, local):
    if local is None:
        return download(url)
    raw = local.read_bytes()
    return raw, {"url": url, "sha256": hashlib.sha256(raw).hexdigest()}


def kidney(*, local=None):
    raw, source = _benchmark_bytes(CKD_URL, local)
    frame = pd.read_csv(io.BytesIO(raw), na_values="?").rename(columns={"wbcc": "wc", "rbcc": "rc", "class": "target"})
    encodings = {
        "rbc": {"normal": 0, "abnormal": 1}, "pc": {"normal": 0, "abnormal": 1},
        "pcc": {"notpresent": 0, "present": 1}, "ba": {"notpresent": 0, "present": 1},
        "appet": {"poor": 0, "good": 1},
        **dict.fromkeys(["htn", "dm", "cad", "pe", "ane"], {"no": 0, "yes": 1}),
        "target": {"notckd": 0, "ckd": 1},
    }
    for name, encoding in encodings.items():
        frame[name] = frame[name].astype("string").str.strip().map(encoding)
    for name in CKDFeatures.model_fields:
        frame[name] = pd.to_numeric(frame[name], errors="coerce")
    return frame[[*CKDFeatures.model_fields, "target"]], source, [name for name in encodings if name != "target"]


def liver(*, local=None):
    raw, source = _benchmark_bytes(LIVER_URL, local)
    frame = pd.read_csv(io.BytesIO(raw))
    frame.columns = [*LiverDiseaseFeatures.model_fields, "target"]
    frame["gender"] = frame["gender"].str.strip().str.lower().map({"female": 0, "male": 1})
    frame["target"] = frame["target"].map({1: 1, 2: 0})
    return frame, source, ["gender"]


def select_threshold(labels, probabilities):
    candidates = np.linspace(0.05, 0.95, 181)
    ranked = []
    for threshold in candidates:
        predicted = probabilities >= threshold
        tn, fp, fn, tp = confusion_matrix(labels, predicted, labels=[0, 1]).ravel()
        sensitivity = tp / (tp + fn) if tp + fn else 0
        specificity = tn / (tn + fp) if tn + fp else 0
        ranked.append((sensitivity + specificity - 1, -abs(threshold - 0.5), threshold))
    return float(max(ranked)[2])


def metrics(labels, probabilities, threshold, seed=42):
    predicted = probabilities >= threshold
    labels = np.asarray(labels, dtype=int)
    probabilities = np.asarray(probabilities, dtype=float)
    rng = np.random.default_rng(seed)
    classes = [np.flatnonzero(labels == label) for label in (0, 1)]
    bootstrap = {key: [] for key in ("roc_auc", "precision", "recall", "f1", "brier")}
    for _ in range(1000):
        sample = np.concatenate([rng.choice(indexes, size=len(indexes), replace=True) for indexes in classes])
        truth = labels[sample]
        scores = probabilities[sample]
        guesses = scores >= threshold
        values = {
            "roc_auc": roc_auc_score(truth, scores),
            "precision": precision_score(truth, guesses, zero_division=0),
            "recall": recall_score(truth, guesses, zero_division=0),
            "f1": f1_score(truth, guesses, zero_division=0),
            "brier": brier_score_loss(truth, scores),
        }
        for key, value in values.items():
            bootstrap[key].append(float(value))
    intervals = {
        key: [float(value) for value in np.quantile(values, [0.025, 0.975])]
        for key, values in bootstrap.items()
    }
    edges = np.linspace(0, 1, 6)
    calibration = []
    for lower, upper in zip(edges[:-1], edges[1:]):
        selected = (probabilities >= lower) & (probabilities < upper if upper < 1 else probabilities <= upper)
        if selected.any():
            calibration.append({
                "lower": float(lower), "upper": float(upper), "n": int(selected.sum()),
                "mean_probability": float(probabilities[selected].mean()),
                "observed_fraction": float(labels[selected].mean()),
            })
    return {
        "rows": len(labels),
        "positives": int(np.sum(labels)),
        "roc_auc": float(roc_auc_score(labels, probabilities)),
        "precision": float(precision_score(labels, predicted, zero_division=0)),
        "recall": float(recall_score(labels, predicted, zero_division=0)),
        "f1": float(f1_score(labels, predicted, zero_division=0)),
        "accuracy": float(accuracy_score(labels, predicted)),
        "brier": float(brier_score_loss(labels, probabilities)),
        "threshold": float(threshold),
        "confusion_matrix": confusion_matrix(labels, predicted, labels=[0, 1]).tolist(),
        "calibration_bins": calibration,
        "uncertainty_95": intervals,
    }


def error_patterns(frame, labels, probabilities, threshold, feature, bins):
    labels = np.asarray(labels, dtype=int)
    predicted = np.asarray(probabilities) >= threshold
    values = pd.to_numeric(frame[feature], errors="coerce").to_numpy()
    result = []
    for lower, upper, label in bins:
        selected = (values >= lower) & (values < upper)
        if not selected.any():
            continue
        truth = labels[selected]
        guesses = predicted[selected]
        result.append({
            "feature": feature,
            "group": label,
            "n": int(selected.sum()),
            "false_positives": int(np.sum((truth == 0) & guesses)),
            "false_negatives": int(np.sum((truth == 1) & ~guesses)),
        })
    return result


def exclusion_counts(frame, features):
    conflicting = frame.groupby(features, dropna=False)["target"].transform("nunique").gt(1)
    consistent = frame.loc[~conflicting]
    duplicate = consistent.duplicated(features)
    unique = consistent.loc[~duplicate]
    return unique, {
        "conflicting_feature_groups": int(conflicting.sum()),
        "duplicate_rows": int(duplicate.sum()),
        "total_excluded": int(conflicting.sum() + duplicate.sum()),
    }


def train_tabular(name, loader):
    frame, source, categorical = loader()
    if frame["target"].isna().any():
        raise ValueError(f"Unexpected {name} target labels.")
    features = frame.columns.drop("target").tolist()
    unique, exclusions = exclusion_counts(frame, features)
    train, test = train_test_split(unique, test_size=0.25, stratify=unique["target"], random_state=42)
    model = build_pipeline([name for name in features if name not in categorical], categorical)
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    training_oof = cross_val_predict(
        model, train[features], train["target"].astype(int), cv=folds, method="predict_proba",
    )[:, 1]
    threshold = select_threshold(train["target"].astype(int), training_oof)
    model.fit(train[features], train["target"].astype(int))
    probabilities = model.predict_proba(test[features])[:, 1]
    baseline = DummyClassifier(strategy="prior").fit(train[features], train["target"].astype(int))
    baseline_probabilities = baseline.predict_proba(test[features])[:, 1]
    reference = {key: float(train[key].mode().iloc[0] if key in categorical else train[key].median())
                 for key in features}
    joblib.dump({"model": model, "feature_names": features, "reference": reference, "threshold": threshold},
                MODELS / f"{name}_public.joblib", compress=3)
    test_labels = test["target"].astype(int)
    errors = []
    if name == "diabetes":
        errors.extend(error_patterns(test, test_labels, probabilities, threshold, "glucose", [
            (0, 100, "<100"), (100, 126, "100-125"), (126, float("inf"), ">=126"),
        ]))
        errors.extend(error_patterns(test, test_labels, probabilities, threshold, "bmi", [
            (0, 25, "<25"), (25, 30, "25-29.9"), (30, 35, "30-34.9"), (35, float("inf"), ">=35"),
        ]))
    elif name == "liver_disease":
        errors.extend(error_patterns(test, test_labels, probabilities, threshold, "total_bilirubin", [
            (0, 1, "<1"), (1, 2, "1-1.99"), (2, 3, "2-2.99"), (3, float("inf"), ">=3"),
        ]))
        errors.extend(error_patterns(test, test_labels, probabilities, threshold, "albumin", [
            (0, 3.5, "<3.5"), (3.5, 4, "3.5-3.99"), (4, float("inf"), ">=4"),
        ]))
    target_labels = {
        "diabetes": "OpenML tested_positive",
        "ckd": "UCI class=ckd",
        "liver_disease": "ILPD Selector=1",
    }
    return {
        **source,
        "model_version": "3.0",
        "dataset_version": source["sha256"],
        "target": target_labels[name],
        "feature_names": features,
        "exclusions": exclusions,
        "split": {
            "method": "stratified random holdout",
            "test_fraction": 0.25,
            "seed": 42,
            "training_rows": len(train),
            "evaluation_rows": len(test),
        },
        "threshold_selection": {
            "method": "maximize Youden J on five-fold training-only out-of-fold probabilities",
            "threshold": threshold,
            "final_evaluation_used_for_selection": False,
        },
        "evaluation": metrics(test_labels, probabilities, threshold),
        "baseline": {
            "method": "DummyClassifier(strategy='prior')",
            "evaluation": metrics(test_labels, baseline_probabilities, 0.5, seed=43),
        },
        "error_patterns": errors,
        "independent_validation": "No compatible independent dataset evaluated.",
    }


def train_pneumonia():
    raw, source = download(PNEUMONIA_URL)
    if hashlib.md5(raw).hexdigest() != "28209eda62fecd6e6a2d98b1501bb15f":
        raise ValueError("PneumoniaMNIST archive checksum mismatch.")
    with np.load(io.BytesIO(raw), allow_pickle=False) as data:
        train = data["train_images"]
        test = data["test_images"]
        train_labels = data["train_labels"].ravel()
        test_labels = data["test_labels"].ravel()
    training_images = {image.tobytes() for image in train}
    keep = np.array([image.tobytes() not in training_images for image in test])
    model = LogisticRegression(max_iter=1000)
    flattened_train = train.reshape(-1, 784) / 255
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    training_oof = cross_val_predict(
        model, flattened_train, train_labels, cv=folds, method="predict_proba",
    )[:, 1]
    threshold = select_threshold(train_labels, training_oof)
    model.fit(flattened_train, train_labels)
    evaluation_labels = test_labels[keep]
    evaluation_probabilities = model.predict_proba(test[keep].reshape(-1, 784) / 255)[:, 1]
    baseline = DummyClassifier(strategy="prior").fit(flattened_train, train_labels)
    baseline_probabilities = baseline.predict_proba(test[keep].reshape(-1, 784) / 255)[:, 1]
    joblib.dump({"model": model, "threshold": threshold}, MODELS / "pneumonia_public.joblib", compress=3)
    return {
        **source,
        "model_version": "3.0",
        "dataset_version": source["sha256"],
        "target": "PneumoniaMNIST label 1",
        "feature_names": ["784 grayscale pixels (28x28)"],
        "exclusions": {
            "exact_training_image_matches": int((~keep).sum()),
            "evaluation_rows_before_exclusion": len(test_labels),
            "evaluation_rows_after_exclusion": len(evaluation_labels),
        },
        "split": {
            "method": "official PneumoniaMNIST train/test split",
            "training_rows": len(train),
            "evaluation_rows": len(evaluation_labels),
        },
        "threshold_selection": {
            "method": "maximize Youden J on five-fold training-only out-of-fold probabilities",
            "threshold": threshold,
            "final_evaluation_used_for_selection": False,
        },
        "evaluation": metrics(evaluation_labels, evaluation_probabilities, threshold),
        "baseline": {
            "method": "DummyClassifier(strategy='prior')",
            "evaluation": metrics(evaluation_labels, baseline_probabilities, 0.5, seed=43),
        },
        "error_patterns": [],
        "independent_validation": "No compatible independent dataset evaluated.",
    }


def main():
    report = {name: train_tabular(name, loader)
              for name, loader in [("diabetes", diabetes), ("ckd", kidney), ("liver_disease", liver)]}
    report["pneumonia"] = train_pneumonia()
    (MODELS / "public_disease_metrics.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    write_public_reports(report)


if __name__ == "__main__":
    main()
