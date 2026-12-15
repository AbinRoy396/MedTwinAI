"""Validation-only candidate selection and one-time v1.5 stroke holdout replay.

The target is NHANES self-reported ever-stroke status, not future stroke.
The held-out test split is used only after model/threshold selection is frozen.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, balanced_accuracy_score,
                             brier_score_loss, confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from scripts.v15_data import cohort, group
from scripts.v15_fetch import outside


def metrics(y, p, threshold):
    pred = p >= threshold
    tn, fp, fn, tp = map(int, confusion_matrix(y, pred, labels=[0, 1]).ravel())
    return {
        "n": int(len(y)), "threshold": float(threshold),
        "accuracy": float(accuracy_score(y, pred)),
        "balanced_accuracy": float(balanced_accuracy_score(y, pred)),
        "precision": float(precision_score(y, pred, zero_division=0)),
        "sensitivity": float(recall_score(y, pred, zero_division=0)),
        "specificity": float(tn / (tn + fp)), "f1": float(f1_score(y, pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y, p)), "pr_auc": float(average_precision_score(y, p)),
        "brier": float(brier_score_loss(y, p)), "confusion_matrix": [[tn, fp], [fn, tp]],
        "false_positives": fp, "false_negatives": fn,
    }


def main(root: Path, output: Path):
    rows, _, _ = cohort(root, "stroke")
    split = {s: [r for r in rows if group(r[0]) == s] for s in ("train", "validation", "test")}
    def arrays(name):
        part = split[name]
        return np.asarray([r[1] for r in part], dtype=float), np.asarray([r[2] for r in part], dtype=int)
    x, y = arrays("train")
    xv, yv = arrays("validation")
    xt, yt = arrays("test")
    candidates = {
        "logistic_l2_balanced": make_pipeline(SimpleImputer(strategy="median", add_indicator=True), StandardScaler(),
            LogisticRegression(C=0.1, class_weight="balanced", max_iter=3000, random_state=1515)),
        "random_forest_balanced": make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
            RandomForestClassifier(n_estimators=500, min_samples_leaf=8, max_features="sqrt",
                                   class_weight="balanced", random_state=1515, n_jobs=1)),
        "extra_trees_balanced": make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
            ExtraTreesClassifier(n_estimators=500, min_samples_leaf=8, max_features="sqrt",
                                 class_weight="balanced", random_state=1515, n_jobs=1)),
        "hist_gradient_boosting": make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
            HistGradientBoostingClassifier(max_iter=150, max_leaf_nodes=7, l2_regularization=2.0,
                                           random_state=1515)),
    }
    val_results = []
    fitted = {}
    thresholds = np.unique(np.r_[np.linspace(0.001, 0.5, 1000), 1.0])
    for name, model in candidates.items():
        model.fit(x, y)
        pv = model.predict_proba(xv)[:, 1]
        options = []
        for threshold in thresholds:
            m = metrics(yv, pv, threshold)
            if m["sensitivity"] >= 0.70:
                options.append(m)
        if not options:
            val_results.append({"model": name, "eligible": False, "reason": "No validation threshold reaches 70% sensitivity"})
            continue
        chosen = max(options, key=lambda m: (m["precision"], m["balanced_accuracy"], -m["brier"], m["threshold"]))
        val_results.append({"model": name, "eligible": True, "selection_rule": "maximize validation precision subject to sensitivity >= 0.70; ties by balanced accuracy, lower Brier, then higher threshold", "validation": chosen})
        fitted[name] = (model, chosen)
    if not fitted:
        raise RuntimeError("No candidate met the validation sensitivity constraint")
    selected_name, (selected, val_metric) = max(fitted.items(), key=lambda item: (
        item[1][1]["precision"], item[1][1]["balanced_accuracy"], -item[1][1]["brier"], item[0]))
    pt = selected.predict_proba(xt)[:, 1]
    result = {
        "task": "cross-sectional self-reported historical stroke status (NHANES MCQ160F); not future stroke prediction",
        "split_counts": {name: len(part) for name, part in split.items()},
        "decision_rule": "select on validation only: highest precision among classifiers with sensitivity >= 0.70; tie break balanced accuracy, lower Brier, model id",
        "candidates": val_results,
        "selected_model": selected_name,
        "selected_validation_metrics": val_metric,
        "held_out_test_metrics": metrics(yt, pt, val_metric["threshold"]),
        "baseline_v15": {
            "accuracy": 0.6239855725879171, "balanced_accuracy": 0.6998650251544031,
            "precision": 0.08126410835214447, "sensitivity": 0.782608695652174,
            "specificity": 0.6171213546566322, "f1": 0.147239263803681,
            "roc_auc": 0.7513190723546976, "pr_auc": 0.09832801635056737,
            "brier": 0.03885962861240877, "confusion_matrix": [[656, 407], [10, 36]],
            "false_positives": 407, "false_negatives": 10, "n": 1109,
        },
        "test_use": "single final evaluation after validation-only candidate and threshold selection",
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-root", type=outside, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    main(args.data_root, args.output)
