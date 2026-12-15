"""Validation-only candidate selection and one-time v1.5 stroke holdout replay.

The target is NHANES self-reported ever-stroke status, not future stroke.
The held-out test split is used only after model/threshold selection is frozen.
"""
from __future__ import annotations

import json
from pathlib import Path
from math import comb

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


def paired_comparison(y, baseline_p, candidate_p, baseline_threshold, candidate_threshold,
                      bootstrap_repetitions=10000, seed=161):
    """Paired percentile bootstrap over held-out people; never used for selection."""
    rng = np.random.default_rng(seed)
    y = np.asarray(y, dtype=int)
    bp = np.asarray(baseline_p, dtype=float) >= baseline_threshold
    cp = np.asarray(candidate_p, dtype=float) >= candidate_threshold
    positive = np.flatnonzero(y == 1)
    negative = np.flatnonzero(y == 0)
    both = np.arange(len(y))

    def ci(values):
        return [float(np.quantile(values, .025)), float(np.quantile(values, .975))]

    acc_delta, sens_delta, spec_delta, fp_delta, fn_delta, brier_delta = [], [], [], [], [], []
    for _ in range(bootstrap_repetitions):
        ix = rng.choice(both, len(both), replace=True)
        pos = rng.choice(positive, len(positive), replace=True)
        neg = rng.choice(negative, len(negative), replace=True)
        acc_delta.append(float(np.mean(cp[ix] == y[ix]) - np.mean(bp[ix] == y[ix])))
        sens_delta.append(float(np.mean(cp[pos]) - np.mean(bp[pos])))
        spec_delta.append(float(np.mean(~cp[neg]) - np.mean(~bp[neg])))
        fp_delta.append(int(np.sum(cp[neg]) - np.sum(bp[neg])))
        fn_delta.append(int(np.sum(~cp[pos]) - np.sum(~bp[pos])))
        brier_delta.append(float(np.mean((candidate_p[ix]-y[ix])**2) - np.mean((baseline_p[ix]-y[ix])**2)))

    # Exact two-sided McNemar test on discordant correctness pairs.
    b_correct = bp == y
    c_correct = cp == y
    candidate_only = int(np.sum(c_correct & ~b_correct))
    baseline_only = int(np.sum(b_correct & ~c_correct))
    n = candidate_only + baseline_only
    p_value = 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, k) for k in range(min(candidate_only, baseline_only)+1)) / (2**n))
    return {
        "method": "paired percentile bootstrap over test people; 10,000 replicates; no model/threshold selection; exact two-sided McNemar on accuracy",
        "confidence_level": 0.95,
        "differences_candidate_minus_original": {
            "accuracy": {"point": float(np.mean(c_correct)-np.mean(b_correct)), "ci95": ci(acc_delta)},
            "sensitivity": {"point": float(np.mean(cp[positive])-np.mean(bp[positive])), "ci95": ci(sens_delta), "positive_test_n": int(len(positive))},
            "specificity": {"point": float(np.mean(~cp[negative])-np.mean(~bp[negative])), "ci95": ci(spec_delta)},
            "false_positives": {"point": int(np.sum(cp[negative])-np.sum(bp[negative])), "ci95": [int(np.quantile(fp_delta,.025)), int(np.quantile(fp_delta,.975))]},
            "false_negatives": {"point": int(np.sum(~cp[positive])-np.sum(~bp[positive])), "ci95": [int(np.quantile(fn_delta,.025)), int(np.quantile(fn_delta,.975))]},
            "brier": {"point": float(np.mean((candidate_p-y)**2)-np.mean((baseline_p-y)**2)), "ci95": ci(brier_delta)},
        },
        "mcnemar_accuracy": {"candidate_only_correct": candidate_only, "baseline_only_correct": baseline_only, "p_value": p_value},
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
    test_ids = [row[0] for row in split["test"]]
    baseline_rows = json.loads((root / "stroke" / "predictions.json").read_text(encoding="utf-8"))
    baseline_by_id = {row[0]: (int(row[1]), float(row[2])) for row in baseline_rows}
    if set(test_ids) != set(baseline_by_id):
        raise RuntimeError("Baseline predictions do not exactly match the candidate held-out subject IDs")
    baseline_y = np.asarray([baseline_by_id[key][0] for key in test_ids], dtype=int)
    if not np.array_equal(yt, baseline_y):
        raise RuntimeError("Baseline/candidate held-out labels are not identical")
    baseline_p = np.asarray([baseline_by_id[key][1] for key in test_ids], dtype=float)
    result = {
        "task": "cross-sectional self-reported historical stroke status (NHANES MCQ160F); not future stroke prediction",
        "split_counts": {name: len(part) for name, part in split.items()},
        "decision_rule": "select on validation only: highest precision among classifiers with sensitivity >= 0.70; tie break balanced accuracy, lower Brier, model id",
        "candidates": val_results,
        "selected_model": selected_name,
        "selected_validation_metrics": val_metric,
        "held_out_test_metrics": metrics(yt, pt, val_metric["threshold"]),
        "paired_test_comparison": paired_comparison(yt, baseline_p, pt, .03, val_metric["threshold"]),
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
