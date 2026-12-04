"""Offline Phase 19 tabular experiments. Do not publish these checkpoints."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from time import perf_counter

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss,
                             confusion_matrix, f1_score, precision_score, roc_auc_score)
from sklearn.model_selection import train_test_split
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ai.model_artifacts import MODEL_ROOT
from ai.train_public_diseases import exclusion_counts, kidney, liver

SEED = 1907


def measure(labels, scores, threshold):
    predicted = scores >= threshold
    tn, fp, fn, tp = confusion_matrix(labels, predicted, labels=[0, 1]).ravel().tolist()
    return {"accuracy": accuracy_score(labels, predicted), "precision": precision_score(labels, predicted, zero_division=0),
            "sensitivity": tp / (tp + fn), "specificity": tn / (tn + fp), "f1": f1_score(labels, predicted),
            "auroc": roc_auc_score(labels, scores), "average_precision": average_precision_score(labels, scores),
            "brier": brier_score_loss(labels, scores), "confusion": [[tn, fp], [fn, tp]]}


def choose_threshold(labels, scores):
    eligible = []
    for threshold in np.linspace(.05, .95, 91):
        tn, fp, fn, tp = confusion_matrix(labels, scores >= threshold, labels=[0, 1]).ravel()
        if tn / (tn + fp) >= .60:
            eligible.append((tp / (tp + fn), tn / (tn + fp), float(threshold)))
    return max(eligible)[2] if eligible else 1.0


def partitions(frame):
    develop, test = train_test_split(frame, test_size=.25, random_state=SEED, stratify=frame.target)
    train, val = train_test_split(develop, test_size=.25, random_state=SEED, stratify=develop.target)
    return train, val, test


def logistic():
    return make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced"))


def train(data, output):
    started = perf_counter()
    release = json.loads((MODEL_ROOT / "public_disease_metrics.json").read_text(encoding="utf-8"))
    results = {}
    for label, filename, loader in (("ckd", "ckd.csv", kidney), ("liver_disease", "ilpd.csv", liver)):
        frame, source, _ = loader(local=data / filename)
        if source["sha256"] != release[label]["dataset_version"]:
            raise ValueError("training data checksum mismatch")
        features = list(frame.columns.drop("target"))
        unique, excluded = exclusion_counts(frame, features)
        # Restrict comparisons to one split, screening exact feature overlap
        # even under the reduced CKD feature contract.
        if label == "ckd":
            unique, restricted_excluded = exclusion_counts(unique, ["age", "bp"])
            excluded["restricted_feature_exclusions"] = restricted_excluded
        train_set, validation, test_set = partitions(unique)
        if label == "ckd":
            experiments = [("age_bp", ["age", "bp"], logistic(), False),
                           ("missingness_only", features, logistic(), True)]
        else:
            experiments = [("logistic", features, logistic(), False),
                           ("forest", features, make_pipeline(SimpleImputer(), RandomForestClassifier(
                               n_estimators=100, min_samples_leaf=5, class_weight="balanced",
                               random_state=SEED, n_jobs=2,
                           )), False)]
        candidates = []
        for name, columns, model, missing in experiments:
            def matrix(dataframe):
                x = dataframe[columns]
                return x.isna().astype(float) if missing else x

            start = perf_counter()
            model.fit(matrix(train_set), train_set.target)
            val_scores = model.predict_proba(matrix(validation))[:, 1]
            threshold = choose_threshold(validation.target, val_scores)
            elapsed = perf_counter() - start
            test_scores = model.predict_proba(matrix(test_set))[:, 1]
            destination = output / f"{label}-{name}.joblib"
            joblib.dump({"estimator": model, "feature_order": columns, "missingness_only": missing,
                         "threshold": threshold, "release": "phase19-offline-v1"}, destination)
            candidates.append({"name": name, "validation": measure(validation.target, val_scores, threshold),
                               "test": measure(test_set.target, test_scores, threshold), "threshold": threshold,
                               "fit_and_validation_seconds": elapsed,
                               "artifact_sha256": sha256(destination.read_bytes()).hexdigest()})
        results[label] = {"source": source, "excluded": excluded, "rows": [len(train_set), len(validation), len(test_set)],
                          "test_positives": int(test_set.target.sum()), "runs": candidates,
                          "prior_baseline": measure(test_set.target, np.full(len(test_set), train_set.target.mean()), .5)}
    return {"seed": SEED, "wall_seconds": perf_counter() - started, "results": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.output.resolve().is_relative_to(Path(__file__).resolve().parents[1]):
        parser.error("Artifact directory must be outside the repository.")
    args.output.mkdir(exist_ok=True, parents=True)
    print(json.dumps(train(args.data, args.output), indent=2))
