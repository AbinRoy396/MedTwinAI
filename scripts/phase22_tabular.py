"""Bounded Phase 22 tabular comparisons; outputs remain offline research artifacts."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, balanced_accuracy_score,
                             brier_score_loss, confusion_matrix, f1_score, precision_score,
                             roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ai.train_public_diseases import exclusion_counts, kidney, liver
from scripts.phase21_diabetes import FEATURES as DIABETES_FEATURES
from scripts.phase21_diabetes import load_dataset as load_diabetes
from scripts.phase21_diabetes import partitions as diabetes_partitions

SEED = 2201
MIN_SPECIFICITY = 0.60
THRESHOLDS = np.linspace(0.05, 0.95, 91)


def metrics(labels, probabilities, threshold):
    labels = np.asarray(labels, dtype=int)
    probabilities = np.asarray(probabilities, dtype=float)
    predicted = probabilities >= threshold
    tn, fp, fn, tp = confusion_matrix(labels, predicted, labels=[0, 1]).ravel().tolist()
    edges = np.linspace(0.0, 1.0, 11)
    calibration_error = 0.0
    for lower, upper in zip(edges[:-1], edges[1:]):
        mask = ((probabilities >= lower) &
                (probabilities < upper if upper < 1 else probabilities <= upper))
        if mask.any():
            calibration_error += mask.mean() * abs(probabilities[mask].mean() - labels[mask].mean())
    return {
        "accuracy": float(accuracy_score(labels, predicted)),
        "balanced_accuracy": float(balanced_accuracy_score(labels, predicted)),
        "sensitivity": float(tp / (tp + fn)) if tp + fn else None,
        "specificity": float(tn / (tn + fp)) if tn + fp else None,
        "precision": float(precision_score(labels, predicted, zero_division=0)),
        "f1": float(f1_score(labels, predicted, zero_division=0)),
        "auroc": float(roc_auc_score(labels, probabilities)),
        "auprc": float(average_precision_score(labels, probabilities)),
        "brier": float(brier_score_loss(labels, probabilities)),
        "ece_10_bins": float(calibration_error),
        "threshold": float(threshold),
        "confusion_tn_fp_fn_tp": [tn, fp, fn, tp],
        "sample_count": int(len(labels)),
        "positive_count": int(labels.sum()),
        "negative_count": int(len(labels) - labels.sum()),
    }


def choose_threshold(labels, probabilities):
    candidates = []
    for threshold in THRESHOLDS:
        result = metrics(labels, probabilities, threshold)
        if result["specificity"] >= MIN_SPECIFICITY:
            candidates.append(result)
    if not candidates:
        return 1.0
    return max(candidates, key=lambda row: (
        row["sensitivity"], row["specificity"], -abs(row["threshold"] - 0.5)
    ))["threshold"]


def candidate_specs():
    return [
        ("logistic_c01", "logistic", 0.1),
        ("logistic_c1", "logistic", 1.0),
        ("logistic_c10", "logistic", 10.0),
        ("random_forest_leaf3", "random_forest", 3),
        ("random_forest_leaf8", "random_forest", 8),
        ("extra_trees_leaf3", "extra_trees", 3),
        ("extra_trees_leaf8", "extra_trees", 8),
        ("hist_gradient_boosting", "hist_gradient_boosting", None),
    ]


def model_for(kind, parameter, columns, categorical=()):
    preprocess = ColumnTransformer(
        [
            ("numeric", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
             [column for column in columns if column not in categorical]),
            ("categorical", make_pipeline(
                SimpleImputer(strategy="most_frequent"),
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
            ), [column for column in columns if column in categorical]),
        ],
        remainder="drop",
    )
    if kind == "logistic":
        estimator = LogisticRegression(C=parameter, max_iter=1500, class_weight="balanced",
                                       random_state=SEED)
    elif kind == "random_forest":
        estimator = RandomForestClassifier(n_estimators=300, min_samples_leaf=parameter,
                                           class_weight="balanced", max_features="sqrt",
                                           random_state=SEED, n_jobs=2)
    elif kind == "extra_trees":
        estimator = ExtraTreesClassifier(n_estimators=300, min_samples_leaf=parameter,
                                         class_weight="balanced", max_features="sqrt",
                                         random_state=SEED, n_jobs=2)
    else:
        estimator = HistGradientBoostingClassifier(
            max_iter=100, learning_rate=0.05, l2_regularization=1.0,
            class_weight="balanced", random_state=SEED,
        )
        preprocess = ColumnTransformer(
            [
                ("numeric", make_pipeline(SimpleImputer(strategy="median"), StandardScaler()),
                 [column for column in columns if column not in categorical]),
                ("categorical", make_pipeline(
                    SimpleImputer(strategy="most_frequent"),
                    OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                ), [column for column in columns if column in categorical]),
            ],
            remainder="drop",
            sparse_threshold=0.0,
        )
    return make_pipeline(preprocess, estimator)


def load_task(task, data_dir):
    if task == "diabetes_529":
        source = data_dir / "diabetes_early_stage.csv"
        features, labels, groups, unique_count = load_diabetes(source)
        frame = features.copy()
        frame["target"] = labels.to_numpy()
        return frame, DIABETES_FEATURES, {
            "name": "UCI Early Stage Diabetes Risk Prediction",
            "version": "UCI dataset 529",
            "license": "CC BY 4.0",
            "url": "https://archive.ics.uci.edu/dataset/529/early+stage+diabetes+risk+prediction+dataset",
            "sha256": sha256(source.read_bytes()).hexdigest(),
            "patient_ids_available": False,
            "unique_feature_vectors": unique_count,
            "duplicate_rows": len(frame) - unique_count,
        }, groups
    filename, loader, display, url = (
        ("ckd.csv", kidney, "UCI Chronic Kidney Disease", "https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease")
        if task == "ckd" else
        ("ilpd.csv", liver, "UCI Indian Liver Patient Dataset", "https://archive.ics.uci.edu/dataset/225/ilpd")
    )
    source = data_dir / filename
    frame, source_info, _ = loader(local=source)
    feature_columns = list(frame.columns.drop("target"))
    frame, exclusions = exclusion_counts(frame, feature_columns)
    frame = frame.reset_index(drop=True)
    return frame, feature_columns, {
        "name": display, "version": "UCI release used in Phase 19",
        "license": "CC BY 4.0", "url": url,
        "sha256": source_info["sha256"], "patient_ids_available": False,
        "duplicate_and_conflict_exclusions": exclusions,
    }, np.arange(len(frame))


def split_task(task, frame, feature_columns, groups):
    if task == "diabetes_529":
        return diabetes_partitions(frame[feature_columns], frame["target"], groups)
    development, test = train_test_split(
        np.arange(len(frame)), test_size=0.25, random_state=SEED,
        stratify=frame["target"],
    )
    train, validation = train_test_split(
        development, test_size=1 / 3, random_state=SEED + 1,
        stratify=frame.iloc[development]["target"],
    )
    return train, validation, test


def run(task, data_dir, output_dir):
    started = perf_counter()
    data_dir, output_dir = data_dir.resolve(), output_dir.resolve()
    repository = Path(__file__).resolve().parents[1]
    if output_dir.is_relative_to(repository):
        raise ValueError("Phase 22 artifacts must be stored outside the repository")
    output_dir.mkdir(parents=True, exist_ok=True)
    frame, features, dataset, groups = load_task(task, data_dir)
    labels = frame["target"].astype(int)
    categorical = DIABETES_FEATURES[1:] if task == "diabetes_529" else ()
    train, validation, test = split_task(task, frame, features, groups)
    if task == "diabetes_529":
        for left, right in ((train, validation), (train, test), (validation, test)):
            if set(groups[left]).intersection(groups[right]):
                raise RuntimeError("Duplicate feature profiles cross partitions")
    for part in (train, validation, test):
        if set(labels.iloc[part].unique()) != {0, 1}:
            raise ValueError("Every partition must contain both target classes")
    model_rows = []
    fitted = {}
    for name, kind, parameter in candidate_specs():
        if task == "ckd" and name.startswith("logistic"):
            continue
        selected_features = features
        train_frame = frame.iloc[train]
        validation_frame = frame.iloc[validation]
        model = model_for(kind, parameter, selected_features, categorical)
        fit_start = perf_counter()
        model.fit(train_frame[selected_features], labels.iloc[train])
        fit_seconds = perf_counter() - fit_start
        validation_scores = model.predict_proba(validation_frame[selected_features])[:, 1]
        threshold = choose_threshold(labels.iloc[validation], validation_scores)
        val_metrics = metrics(labels.iloc[validation], validation_scores, threshold)
        model_rows.append({"name": name, "kind": kind, "parameter": parameter,
                           "validation": val_metrics, "fit_seconds": fit_seconds})
        fitted[name] = (model, threshold, kind, parameter)
    if task == "ckd":
        columns = features
        age_bp_model = model_for("logistic", 1.0, ["age", "bp"])
        age_bp_model.fit(frame.iloc[train][["age", "bp"]], labels.iloc[train])
        age_bp_scores = age_bp_model.predict_proba(
            frame.iloc[validation][["age", "bp"]]
        )[:, 1]
        age_bp_threshold = choose_threshold(labels.iloc[validation], age_bp_scores)
        model_rows.append({
            "name": "age_bp_logistic", "kind": "logistic", "parameter": 1.0,
            "validation": metrics(labels.iloc[validation], age_bp_scores, age_bp_threshold),
            "fit_seconds": None,
        })
        fitted["age_bp_logistic"] = (age_bp_model, age_bp_threshold, "logistic", 1.0)
        missing_model = make_pipeline(
            LogisticRegression(C=1.0, max_iter=1500, class_weight="balanced",
                               random_state=SEED),
        )
        train_missing = frame.iloc[train][columns].isna().astype(float)
        val_missing = frame.iloc[validation][columns].isna().astype(float)
        missing_model.fit(train_missing, labels.iloc[train])
        missing_scores = missing_model.predict_proba(val_missing)[:, 1]
        missing_threshold = choose_threshold(labels.iloc[validation], missing_scores)
        model_rows.append({
            "name": "missingness_only", "kind": "logistic_on_missingness_indicators",
            "parameter": None,
            "validation": metrics(labels.iloc[validation], missing_scores, missing_threshold),
            "fit_seconds": None,
        })
        fitted["missingness_only"] = (missing_model, missing_threshold,
                                      "logistic_on_missingness_indicators", None)
    selected = max(
        model_rows,
        key=lambda item: (
            item["validation"]["balanced_accuracy"],
            item["validation"]["sensitivity"],
            item["validation"]["specificity"],
            -item["validation"]["brier"],
            item["name"],
        ),
    )
    model, threshold, kind, parameter = fitted[selected["name"]]
    test_frame = frame.iloc[test]
    if selected["name"] == "missingness_only":
        test_inputs = test_frame[features].isna().astype(float)
    elif selected["name"] == "age_bp_logistic":
        test_inputs = test_frame[["age", "bp"]]
    else:
        test_inputs = test_frame[features]
    test_scores = model.predict_proba(test_inputs)[:, 1]
    test_metrics = metrics(labels.iloc[test], test_scores, threshold)
    artifact = output_dir / f"phase22_{task}_{selected['name']}.joblib"
    artifact_features = ["age", "bp"] if selected["name"] == "age_bp_logistic" else features
    joblib.dump({
        "estimator": model, "feature_order": artifact_features,
        "missingness_only": selected["name"] == "missingness_only",
        "threshold": threshold, "dataset": dataset, "seed": SEED,
        "research_only": True, "clinical_validation": False,
        "selected_by": "highest validation balanced accuracy, then sensitivity, specificity, Brier",
        "task": task,
    }, artifact)
    loaded = joblib.load(artifact)
    smoke = loaded["estimator"].predict_proba(test_inputs.iloc[:1])[:, 1]
    if smoke.shape != (1,) or not np.isfinite(smoke).all():
        raise RuntimeError("Saved artifact failed finite output smoke test")
    return {
        "experiment_id": f"phase22-{task}-seed{SEED}",
        "timestamp_utc": pd.Timestamp.now(tz="UTC").isoformat(),
        "git_worktree_state": "uncommitted working tree; Phase 22 changes recorded separately",
        "task": task,
        "dataset": dataset,
        "split": {
            "method": "feature-profile grouped" if task == "diabetes_529" else "stratified duplicate-screened row holdout",
            "seed": 2101 if task == "diabetes_529" else SEED,
            "model_seed": SEED,
            "train_count": len(train), "validation_count": len(validation), "test_count": len(test),
            "train_positive": int(labels.iloc[train].sum()),
            "validation_positive": int(labels.iloc[validation].sum()),
            "test_positive": int(labels.iloc[test].sum()),
            "patient_overlap_detected": None,
            "patient_overlap_assessment": "Not verifiable: source supplies no patient identifiers.",
            "duplicate_feature_overlap": "none across partitions" if task == "diabetes_529" else "Exact feature rows deduplicated before splitting.",
        },
        "selection_policy": "Validation balanced accuracy, then sensitivity, specificity and Brier; threshold selected on validation with specificity >= 0.60.",
        "models": model_rows,
        "selected_model": selected["name"],
        "threshold": threshold,
        "test_metrics": test_metrics,
        "prior_baseline": metrics(labels.iloc[test],
                                  np.full(len(test), float(labels.iloc[train].mean())), 0.5),
        "artifact": str(artifact),
        "artifact_sha256": sha256(artifact.read_bytes()).hexdigest(),
        "artifact_load_verified": True,
        "validation_smoke_output": float(smoke[0]),
        "wall_seconds": perf_counter() - started,
        "limitations": [
            "Retrospective single-source evaluation; no external validation.",
            "Patient-level independence cannot be verified because patient identifiers are unavailable.",
            "Model performance is research-only and does not establish clinical readiness.",
        ],
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task", choices=("ckd", "liver", "diabetes_529"))
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.task, args.data_dir, args.output_dir), indent=2))
