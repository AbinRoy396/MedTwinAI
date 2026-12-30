"""Conditional quantiles and policy-conditioned conformal intervals on synthetic histories."""
import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from scripts.v5_forecast_adaptive import DEVELOPMENT, HELD_OUT, panel
from scripts.v5_forecast_stress import interval
from scripts.v5_twin_learning import DAYS


def quantile_predictions(train, y, cal, test):
    """Fit independent quantile regressions for each forecast horizon."""
    calibration = np.empty((len(cal), len(DAYS), 3))
    evaluation = np.empty((len(test), len(DAYS), 3))
    for j in range(len(DAYS)):
        for k, q in enumerate((.05, .5, .95)):
            model = HistGradientBoostingRegressor(
                loss="quantile", quantile=q, max_iter=90,
                max_leaf_nodes=15, learning_rate=.08, min_samples_leaf=20,
                l2_regularization=2., early_stopping=False, random_state=955,
            ).fit(train, y[:, j])
            calibration[:, j, k] = model.predict(cal)
            evaluation[:, j, k] = model.predict(test)
    return unpack(calibration), unpack(evaluation)


def unpack(quantiles):
    if quantiles.ndim != 3 or quantiles.shape[2] != 3 or not np.isfinite(quantiles).all():
        raise ValueError("invalid quantiles")
    return quantiles[:, :, 1], quantiles.min(axis=2), quantiles.max(axis=2)


def conformal_score(y, lower, upper):
    if y.shape != lower.shape or y.shape != upper.shape or np.any(lower > upper):
        raise ValueError("incompatible interval")
    return np.maximum(np.maximum(lower - y, y - upper), 0)


def corrections(scores, groups, target_groups, keep):
    """Finite-sample calibration independently within observed-history strata."""
    if scores.shape[0] != len(groups) or len(groups) != len(keep):
        raise ValueError("incompatible calibration")
    result = np.empty((len(target_groups), scores.shape[1]))
    for group in np.unique(target_groups):
        correction = interval(scores[(groups == group) & keep])
        result[target_groups == group] = correction
    return result


def describe(y, point, lower, upper, keep):
    n, available = len(keep), int(keep.sum())
    if not n:
        raise ValueError("empty evaluation scope")
    base = dict(n=n, predicted=available, withheld=n - available,
                availability=available / n, rejection_rate=1 - available/n)
    keys = ("mae", "rmse", "median_absolute_error", "bias", "coverage",
            "width", "interval_score", "calibration_error")
    if not available:
        return dict(base, **dict.fromkeys(keys))
    y, point, lower, upper = [x[keep] for x in (y, point, lower, upper)]
    error = point-y
    coverage = np.mean((lower <= y) & (y <= upper))
    return dict(base, mae=np.abs(error).mean(), rmse=np.sqrt(np.mean(error**2)),
                median_absolute_error=np.median(abs(error)), bias=error.mean(),
                coverage=coverage, width=np.mean(upper-lower),
                interval_score=np.mean(upper-lower+20*conformal_score(y, lower, upper)),
                calibration_error=abs(coverage-.9))


def report(y, predictions, correction, groups, keep):
    point, lower, upper = predictions
    masks = {"all": np.ones(len(y), dtype=bool),
             "development_families": np.isin(groups, DEVELOPMENT),
             "held_out_families": np.isin(groups, HELD_OUT)}
    masks.update({f: groups == f for f in DEVELOPMENT + HELD_OUT})
    return {
        tag: {str(h): describe(y[mask, j], point[mask, j],
                              (lower-correction)[mask, j], (upper+correction)[mask, j],
                              keep[mask])
              for j, h in enumerate(DAYS)}
        for tag, mask in masks.items()
    }


def run():
    train, y_train, _ = panel(951, 400, DEVELOPMENT)
    support, _, _ = panel(952, 150, DEVELOPMENT)
    cal, y_cal, _ = panel(953, 250, DEVELOPMENT)
    test, y_test, groups = panel(954, 500, DEVELOPMENT + HELD_OUT)
    scaler = StandardScaler().fit(train)
    nearest = NearestNeighbors(n_neighbors=5).fit(scaler.transform(train))

    def novelty(x):
        return nearest.kneighbors(scaler.transform(x))[0].mean(axis=1)

    cutoff = np.quantile(novelty(support), .99)
    eligible_cal, eligible_test = novelty(cal) <= cutoff, novelty(test) <= cutoff
    # history_features returns ten history bins, count and two gap summaries
    # before the median absolute deviation of time-adjusted increments.
    noise_edges = np.quantile(train[:, 13], [1/3, 2/3])
    strata_cal = np.digitize(cal[:, 13], noise_edges)
    strata_test = np.digitize(test[:, 13], noise_edges)
    q_cal, q_test = quantile_predictions(train, y_train, cal, test)
    zeros_cal = np.zeros_like(y_cal)
    zeros_test = np.zeros_like(y_test)
    result = {}
    for name, cal_pred, test_pred in (
        ("persistence", (zeros_cal,)*3, (zeros_test,)*3),
        ("quantile", q_cal, q_test),
    ):
        scores = conformal_score(y_cal, *cal_pred[1:])
        for mode, cal_keep, test_keep, cal_group, test_group in (
            ("global", np.ones(len(cal), bool), np.ones(len(test), bool),
             np.zeros(len(cal)), np.zeros(len(test))),
            ("selective", eligible_cal, eligible_test,
             np.zeros(len(cal)), np.zeros(len(test))),
            ("selective_stratified", eligible_cal, eligible_test, strata_cal, strata_test),
        ):
            delta = corrections(scores, cal_group, test_group, cal_keep)
            result[f"{name}_{mode}"] = report(y_test, test_pred, delta, groups, test_keep)
    screens = {}
    for mode in ("global", "selective", "selective_stratified"):
        candidate, baseline = result[f"quantile_{mode}"], result[f"persistence_{mode}"]
        screens[mode] = dict(
            all_horizon_point_improvement=all(candidate["all"][str(h)]["mae"] < baseline["all"][str(h)]["mae"]
                                              for h in DAYS),
            all_horizon_coverage=all(candidate["all"][str(h)]["coverage"] >= .9 for h in DAYS),
            all_family_horizon_coverage=all(candidate[f][str(h)]["coverage"] is not None
                                            and candidate[f][str(h)]["coverage"] >= .9
                                            for f in DEVELOPMENT + HELD_OUT for h in DAYS),
            all_horizon_interval_score_improvement=all(candidate["all"][str(h)]["interval_score"]
                                                       < baseline["all"][str(h)]["interval_score"]
                                                       for h in DAYS),
        )
    return dict(synthetic=True, promoted=False, clinical=False,
                seeds=dict(train=951, novelty=952, calibration=953, evaluation=954),
                partitions=dict(train=len(train), novelty=len(support), calibration=len(cal),
                                evaluation=len(test)), novelty_cutoff=cutoff,
                noise_edges=noise_edges.tolist(),
                calibration_retained=int(eligible_cal.sum()), methods=result, screens=screens)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    with threadpool_limits(1):
        encoded = json.dumps(run(), indent=2, allow_nan=False) + "\n"
    if args.out:
        with args.out.open("x", encoding="utf8") as stream:
            stream.write(encoded)
    else:
        print(encoded, end="")
