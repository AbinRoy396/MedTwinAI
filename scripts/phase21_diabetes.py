"""Reproducible, offline grouped-split experiment for UCI Early Stage Diabetes."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
                             confusion_matrix, f1_score, precision_score, roc_auc_score)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 2101
SOURCE_URL = "https://archive.ics.uci.edu/static/public/529/data.csv"
FEATURES = [
    "age", "gender", "polyuria", "polydipsia", "sudden_weight_loss", "weakness",
    "polyphagia", "genital_thrush", "visual_blurring", "itching", "irritability",
    "delayed_healing", "partial_paresis", "muscle_stiffness", "alopecia", "obesity",
]


def measure(labels, scores):
    predicted = scores >= 0.5
    tn, fp, fn, tp = confusion_matrix(labels, predicted, labels=[0, 1]).ravel().tolist()
    return {
        "accuracy": accuracy_score(labels, predicted),
        "precision": precision_score(labels, predicted, zero_division=0),
        "sensitivity": tp / (tp + fn),
        "specificity": tn / (tn + fp),
        "f1": f1_score(labels, predicted, zero_division=0),
        "auroc": roc_auc_score(labels, scores),
        "auprc": average_precision_score(labels, scores),
        "brier": brier_score_loss(labels, scores),
        "confusion_tn_fp_fn_tp": [tn, fp, fn, tp],
        "threshold": 0.5,
    }


def load_dataset(source):
    frame = pd.read_csv(source)
    if set(frame.columns) != set(FEATURES + ["class"]):
        raise ValueError("Unexpected UCI dataset feature contract")
    frame = frame[FEATURES + ["class"]].copy()
    if frame.isna().any().any():
        raise ValueError("Unexpected missing values in UCI dataset")
    labels = frame.pop("class").astype(str).str.strip().str.lower().map(
        {"positive": 1, "negative": 0}
    )
    if labels.isna().any() or set(labels.unique()) != {0, 1}:
        raise ValueError("Unexpected UCI target labels")
    age = pd.to_numeric(frame["age"], errors="raise")
    if (age < 0).any() or not np.isfinite(age).all():
        raise ValueError("Invalid age values")
    frame["age"] = age
    for column in FEATURES[1:]:
        frame[column] = frame[column].astype(str).str.strip().str.lower()
        if not set(frame[column].unique()).issubset({"yes", "no", "male", "female"}):
            raise ValueError(f"Unexpected category in {column}")
    feature_tuples = list(frame.itertuples(index=False, name=None))
    groups, group_ids = {}, []
    for values in feature_tuples:
        group_ids.append(groups.setdefault(values, len(groups)))
    group_labels = {}
    for group, label in zip(group_ids, labels):
        if group in group_labels and group_labels[group] != label:
            raise ValueError("Duplicate feature vectors have conflicting labels")
        group_labels[group] = label
    return frame, labels.astype(int), np.asarray(group_ids), len(groups)


def partitions(features, labels, groups):
    outer = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    train_validation, test = next(outer.split(features, labels, groups))
    inner = StratifiedGroupKFold(n_splits=4, shuffle=True, random_state=SEED + 1)
    train_relative, validation_relative = next(inner.split(
        features.iloc[train_validation],
        labels.iloc[train_validation],
        groups[train_validation],
    ))
    train = train_validation[train_relative]
    validation = train_validation[validation_relative]
    for first, second in ((train, validation), (train, test), (validation, test)):
        if set(groups[first]).intersection(groups[second]):
            raise RuntimeError("Feature-vector group leakage across data partitions")
    for indices in (train, validation, test):
        if set(labels.iloc[indices].unique()) != {0, 1}:
            raise RuntimeError("A data partition does not contain both classes")
    return train, validation, test


def make_model(kind):
    numeric = make_pipeline(SimpleImputer(strategy="median"), StandardScaler())
    categorical = make_pipeline(
        SimpleImputer(strategy="most_frequent"),
        OneHotEncoder(handle_unknown="ignore"),
    )
    preprocess = ColumnTransformer(
        [("age", numeric, ["age"]), ("symptoms", categorical, FEATURES[1:])]
    )
    classifier = (
        LogisticRegression(max_iter=1000, class_weight="balanced", random_state=SEED)
        if kind == "logistic"
        else RandomForestClassifier(
            n_estimators=200, min_samples_leaf=3, class_weight="balanced",
            random_state=SEED, n_jobs=2,
        )
    )
    return make_pipeline(preprocess, classifier)


def run(source, output):
    started = perf_counter()
    source = source.resolve()
    output = output.resolve()
    if output.is_relative_to(Path(__file__).resolve().parents[1]):
        raise ValueError("Artifacts must be saved outside the repository")
    output.mkdir(exist_ok=True, parents=True)
    features, labels, groups, unique_vectors = load_dataset(source)
    train, validation, test = partitions(features, labels, groups)
    model_results = {}
    for kind in ("logistic", "random_forest"):
        model = make_model(kind)
        fit_start = perf_counter()
        model.fit(features.iloc[train], labels.iloc[train])
        fit_seconds = perf_counter() - fit_start
        validation_scores = model.predict_proba(features.iloc[validation])[:, 1]
        test_scores = model.predict_proba(features.iloc[test])[:, 1]
        artifact = output / f"uci_diabetes_529_{kind}.joblib"
        joblib.dump({
            "estimator": model,
            "feature_order": FEATURES,
            "target": "UCI symptom-survey class (Positive/Negative)",
            "source_url": SOURCE_URL,
            "dataset_sha256": sha256(source.read_bytes()).hexdigest(),
            "seed": SEED,
            "split": "nested StratifiedGroupKFold; exact feature vectors kept together",
            "training_rows": len(train),
            "research_only": True,
        }, artifact)
        loaded = joblib.load(artifact)
        if loaded["feature_order"] != FEATURES or not np.allclose(
            loaded["estimator"].predict_proba(features.iloc[test])[:, 1], test_scores
        ):
            raise RuntimeError("Saved model failed load/inference verification")
        model_results[kind] = {
            "validation": measure(labels.iloc[validation], validation_scores),
            "test": measure(labels.iloc[test], test_scores),
            "fit_seconds": fit_seconds,
            "artifact": str(artifact),
            "artifact_sha256": sha256(artifact.read_bytes()).hexdigest(),
            "load_verified": True,
        }
    train_prevalence = float(labels.iloc[train].mean())
    baseline = measure(labels.iloc[test], np.full(len(test), train_prevalence))
    return {
        "experiment": "UCI Early Stage Diabetes symptom-survey classification",
        "source_url": SOURCE_URL,
        "source_path": str(source),
        "dataset_sha256": sha256(source.read_bytes()).hexdigest(),
        "license": "CC BY 4.0",
        "seed": SEED,
        "patient_ids_available": False,
        "split_grouping": "identical feature vectors are assigned to one partition",
        "rows": len(features),
        "unique_feature_vectors": unique_vectors,
        "duplicate_rows": len(features) - unique_vectors,
        "split_rows": {
            "train": len(train), "validation": len(validation), "test": len(test)
        },
        "split_unique_groups": {
            name: len(set(groups[indices]))
            for name, indices in (("train", train), ("validation", validation), ("test", test))
        },
        "positive_rows": int(labels.sum()),
        "prior_baseline_test": baseline,
        "models": model_results,
        "wall_seconds": perf_counter() - started,
        "limitations": [
            "Symptom-survey classification is not prospective or laboratory-confirmed diabetes prediction.",
            "No patient identifiers are provided; identical feature vectors were grouped to reduce leakage.",
            "Row split metrics may weight repeated identical feature profiles more than once.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.source, args.output), indent=2))
