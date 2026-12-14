"""Fixed exploratory tabular comparison. Run from the repository root."""
import json
import platform
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn import __version__ as sklearn_version
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
                             f1_score, precision_score, roc_auc_score)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import make_pipeline
from threadpoolctl import threadpool_limits

from ai.train_heart_benchmark import FEATURES, CATEGORICAL, build_pipeline, load_site
from ai.train_public_diseases import diabetes, kidney, liver, exclusion_counts

SEED = 42
OUT = Path("research/results/tabular")


def logistic(features, categories):
    return build_pipeline([name for name in features if name not in categories], categories)


def measurements(y, p):
    predicted = p >= .5
    tn, fp, fn, tp = confusion_matrix(y, predicted, labels=[0, 1]).ravel()
    sensitivity = tp / (tp + fn)
    specificity = tn / (tn + fp)
    rng = np.random.default_rng(SEED)
    groups = [np.flatnonzero(y == label) for label in (0, 1)]
    aucs = []
    for _ in range(500):
        i = np.concatenate([rng.choice(g, len(g)) for g in groups])
        aucs.append(roc_auc_score(y[i], p[i]))
    return dict(n=len(y), prevalence=float(y.mean()), accuracy=float((predicted == y).mean()),
                balanced_accuracy=(sensitivity + specificity) / 2, auroc=roc_auc_score(y, p),
                auroc_ci=np.quantile(aucs, [.025, .975]).tolist(),
                average_precision=average_precision_score(y, p), brier=brier_score_loss(y, p),
                sensitivity=sensitivity, specificity=specificity,
                f1=f1_score(y, predicted, zero_division=0),
                precision=precision_score(y, predicted, zero_division=0),
                confusion=[[int(tn), int(fp)], [int(fn), int(tp)]])


def selective_summary(y, p, accept):
    error = (p >= .5) != y
    return dict(accepted=int(accept.sum()), coverage=float(accept.mean()),
                risk=float(error[accept].mean()) if accept.any() else None)


def paired_delta(y, p, baseline, accept):
    rng = np.random.default_rng(SEED)
    groups = [np.flatnonzero(y == label) for label in (0, 1)]
    errors = (p >= .5) != y
    base_errors = (baseline >= .5) != y
    deltas = []
    for _ in range(500):
        i = np.concatenate([rng.choice(g, len(g)) for g in groups])
        if accept[i].any():
            deltas.append(errors[i][accept[i]].mean() - base_errors[i].mean())
    return np.quantile(deltas, [.025, .975]).tolist() if deltas else None


def evaluate_selective(model, calibrator, cutoff, x, y, subgroup=None):
    raw = model.predict_proba(x)[:, 1]
    p = calibrator.predict_proba(raw[:, None])[:, 1]
    accepted = np.maximum(p, 1 - p) >= cutoff
    order = np.argsort(-np.maximum(p, 1 - p), kind="stable")
    error = (p >= .5) != y
    ranking_risk = np.cumsum(error[order]) / np.arange(1, len(y) + 1)
    tied_scores = np.maximum(p, 1 - p)[order]
    ends = np.r_[np.flatnonzero(np.diff(tied_scores)), len(y) - 1]
    tie_invariant_curve = [(int(i + 1) / len(y), float(ranking_risk[i])) for i in ends]
    changed = np.random.default_rng(SEED).random(x.shape) < .25
    corruption = changed & x.notna().to_numpy()
    masked = x.mask(corruption)
    affected = corruption.any(axis=1)
    masked_raw = model.predict_proba(masked)[:, 1]
    masked_p = calibrator.predict_proba(masked_raw[:, None])[:, 1]
    complete = masked.notna().all(axis=1).to_numpy()
    full = complete & (np.maximum(masked_p, 1 - masked_p) >= cutoff)
    policies = {"prediction_only": (masked_raw, np.ones(len(y), dtype=bool)),
                "completeness": (masked_raw, complete), "combined": (masked_p, full)}
    return dict(clean_prediction_only=selective_summary(y, raw, np.ones(len(y), dtype=bool)),
                clean_calibration_only=selective_summary(y, p, np.ones(len(y), dtype=bool)),
                clean_selective=selective_summary(y, p, accepted),
                raw_brier=brier_score_loss(y, raw), calibrated_brier=brier_score_loss(y, p),
                cutoff=float(cutoff), risk_difference_ci=paired_delta(y, p, raw, accepted),
                natural_incomplete_rows=int(x.isna().any(axis=1).sum()),
                subgroup_coverage={str(code): dict(n=int((subgroup == code).sum()),
                    **selective_summary(y[subgroup == code], p[subgroup == code], accepted[subgroup == code]))
                    for code in np.unique(subgroup[np.isfinite(subgroup)])} if subgroup is not None else {},
                risk_coverage=tie_invariant_curve,
                corruption=dict(affected=int(affected.sum()), policies={name: dict(
                    **selective_summary(y, score, keep),
                    accepted_affected=int((keep & affected).sum()),
                    rejected_unaffected=int((~keep & ~affected).sum()))
                    for name, (score, keep) in policies.items()}))


def study(train, evaluations, features, categories, *, ckd=False, subgroup=None):
    x = train[features]
    y = train.target.to_numpy(dtype=int)
    estimators = {
        "prevalence": DummyClassifier(strategy="prior"),
        "logistic": logistic(features, categories),
        "balanced_random_forest": RandomForestClassifier(n_estimators=200, min_samples_leaf=4,
                                                         class_weight="balanced", random_state=SEED),
        "extra_trees": ExtraTreesClassifier(n_estimators=200, min_samples_leaf=4, random_state=SEED),
        "hist_gradient_boosting": HistGradientBoostingClassifier(max_iter=100, random_state=SEED),
    }
    from sklearn.impute import SimpleImputer
    
    for name in ("balanced_random_forest", "extra_trees"):
        estimators[name] = make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                                         estimators[name])
    model = estimators["logistic"]
    folds = StratifiedKFold(5, shuffle=True, random_state=SEED)
    oof = cross_val_predict(model, x, y, cv=folds, method="predict_proba")[:, 1]
    # Cross-fit the calibration layer for operating-point selection.
    calibrator = LogisticRegression(C=1e6)
    selection_p = cross_val_predict(calibrator, oof[:, None], y, cv=folds, method="predict_proba")[:, 1]
    calibrator.fit(oof[:, None], y)
    cutoff = np.quantile(np.maximum(selection_p, 1 - selection_p), .2)
    fit_ms = {}
    for name, estimator in estimators.items():
        start = perf_counter()
        estimator.fit(x, y)
        fit_ms[name] = (perf_counter() - start) * 1000
    ablations = {}
    if ckd:
        restricted = [name for name in features if name in
                      ("age", "bp", "htn", "dm", "cad", "appet", "pe")]
        ablations = {
            "minimal": logistic(["age", "bp"], []).fit(x[["age", "bp"]], y),
            "without_diagnostic_labs": logistic(restricted, [c for c in categories if c in restricted])
                .fit(x[restricted], y),
            "missingness_only": LogisticRegression().fit(x.isna(), y),
        }
    output = {}
    for site, frame in evaluations.items():
        test_x = frame[features]
        truth = frame.target.to_numpy(dtype=int)
        metrics = {name: measurements(truth, estimator.predict_proba(test_x)[:, 1])
                   for name, estimator in estimators.items()}
        for name, estimator in ablations.items():
            inputs = test_x.isna() if name == "missingness_only" else test_x[list(estimator.feature_names_in_)]
            metrics[name] = measurements(truth, estimator.predict_proba(inputs)[:, 1])
        output[site] = dict(models=metrics, selective=evaluate_selective(
            model, calibrator, cutoff, test_x, truth, frame[subgroup].to_numpy(dtype=float) if subgroup else None))
    return dict(training_rows=len(train), fit_ms=fit_ms, evaluations=output)


def run(name):
    if name == "heart":
        raw, source = load_site("cleveland")
        train, audit = exclusion_counts(raw, FEATURES)
        evaluations, external = {}, {}
        for site in ("hungarian", "switzerland", "va"):
            frame, provenance = load_site(site)
            unique, site_audit = exclusion_counts(frame, FEATURES)
            overlap = unique.merge(train[FEATURES].assign(overlap=True), on=FEATURES, how="left")
            evaluations[site] = overlap.loc[overlap.overlap.isna(), [*FEATURES, "target"]]
            external[site] = dict(source=provenance, audit=site_audit,
                                  excluded_training_matches=len(unique) - len(evaluations[site]))
        return dict(source=source, audit=audit, external=external,
                    **study(train, evaluations, FEATURES, CATEGORICAL, subgroup="sex"))

    loader = {"diabetes": diabetes, "ckd": kidney, "liver": liver}[name]
    frame, source, categories = loader()
    features = frame.columns.drop("target").tolist()
    clean, audit = exclusion_counts(frame, features)
    train, test = train_test_split(clean, test_size=.25, stratify=clean.target, random_state=SEED)
    return dict(source=source, audit=audit,
                **study(train, {"holdout": test}, features, categories,
                        ckd=name == "ckd", subgroup="gender" if name == "liver" else None))


def main():
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohorts", nargs="+", choices=("heart", "diabetes", "ckd", "liver"))
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    failed = False
    with threadpool_limits(limits=1):
        for name in args.cohorts:
            try:
                result = run(name)
            except Exception as exc:
                failed = True
                result = dict(error=type(exc).__name__, detail=str(exc))
            result["environment"] = dict(python=platform.python_version(), sklearn=sklearn_version,
                                         platform=platform.platform(), seed=SEED)
            (OUT / f"{name}.json").write_text(json.dumps(result, indent=2, allow_nan=False) + "\n",
                                              encoding="utf-8")
            print(name, "failed" if "error" in result else "completed", flush=True)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())

