"""Synthetic profile challenge for locally scaled conformal intervals."""
import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

from scripts.v5_forecast_stress import interval
from scripts.v5_twin_learning import DAYS, features


DEVELOPMENT = ("stable", "rising", "falling", "seasonal", "step", "sparse", "outlier", "high_noise")
HELD_OUT = ("heavy_tail", "phase_shift")


def history_features(days, values):
    gaps = np.diff(days)
    increments = np.diff(values) / np.sqrt(gaps)
    return np.array([
        *features(days, values),
        len(days), gaps.mean(), gaps.max(),
        np.median(np.abs(increments - np.median(increments))),
        np.quantile(np.abs(increments), .9),
        np.median(np.abs(values - np.median(values))),
        np.max(np.abs(values - np.median(values))),
        np.polyfit(days, values, 1)[0],
    ])


def panel(seed, count, families):
    rng = np.random.default_rng(seed)
    t = np.arange(-90, 181)
    inputs, targets, groups = [], [], []
    for family in families:
        for _ in range(count):
            slope = {"rising": .04, "falling": -.04}.get(family, 0.)
            noise = rng.normal(0, 3 if family == "high_noise" else 1, len(t))
            if family == "heavy_tail":
                noise = rng.standard_t(2, len(t)) * 4
            y = rng.uniform(60, 120) + slope*t + noise
            if family in ("seasonal", "sparse", "outlier", "high_noise", "phase_shift"):
                phase = rng.uniform(0, 2*np.pi)
                angle = t/21 + phase
                if family == "phase_shift":
                    angle = t/7 + phase + (t > 0)*np.pi
                y += 4*np.sin(angle)
            if family == "step":
                y[t >= rng.integers(-40, 41)] += rng.choice([-8., 8.])
            if family == "outlier":
                y[rng.choice(91, 3, replace=False)] += rng.choice([-15., 15.], 3)
            keep = np.r_[0, np.sort(rng.choice(np.arange(1, 90),
                              15 if family == "sparse" else 68, replace=False)), 90]
            inputs.append(history_features(t[keep], y[keep]))
            targets.append(y[90+np.array(DAYS)] - y[90])
            groups.append(family)
    return np.array(inputs), np.array(targets), np.array(groups)


def metrics(errors, widths, keep):
    """Metrics on retained rows. Unavailable metrics remain null."""
    n, available = len(keep), int(keep.sum())
    if not n:
        raise ValueError("empty evaluation group")
    result = dict(n=n, predicted=available, withheld=n-available,
                  availability=available/n, abstention=1-available/n)
    if not available:
        return dict(result, **dict.fromkeys(
            ("mae", "rmse", "bias", "median_absolute_error", "coverage",
             "width", "interval_score", "calibration_error")))
    err, radius = errors[keep], widths[keep]/2
    coverage = np.mean(np.abs(err) <= radius)
    return dict(result, mae=np.mean(abs(err)), rmse=np.sqrt(np.mean(err**2)),
                median_absolute_error=np.median(abs(err)), bias=np.mean(err),
                coverage=coverage, width=np.mean(radius*2),
                interval_score=np.mean(2*radius + 20*np.maximum(abs(err)-radius, 0)),
                calibration_error=abs(coverage-.9))


def forecast_report(errors, radii, families, keep):
    widths = np.broadcast_to(2*radii, errors.shape)
    scopes = {"all": np.ones(len(keep), dtype=bool),
              "development_families": np.isin(families, DEVELOPMENT),
              "held_out_families": np.isin(families, HELD_OUT)}
    scopes.update({f: families == f for f in DEVELOPMENT + HELD_OUT})
    return {
        label: {str(h): metrics(errors[scope, j], widths[scope, j], keep[scope])
                for j, h in enumerate(DAYS)}
        for label, scope in scopes.items()
    }


def run():
    train, train_y, _ = panel(921, 400, DEVELOPMENT)
    scale_x, scale_y, _ = panel(922, 200, DEVELOPMENT)
    cal, cal_y, _ = panel(923, 200, DEVELOPMENT)
    test, test_y, groups = panel(924, 500, DEVELOPMENT+HELD_OUT)
    point = ExtraTreesRegressor(n_estimators=96, min_samples_leaf=8,
                                random_state=925, n_jobs=1).fit(train, train_y)
    scaler = StandardScaler().fit(train)
    neighbors = NearestNeighbors(n_neighbors=5).fit(scaler.transform(train))

    def novelty(x):
        return neighbors.kneighbors(scaler.transform(x))[0].mean(axis=1)

    cutoff = np.quantile(novelty(cal), .99)
    keep = novelty(test) <= cutoff
    everyone = np.ones(len(test), dtype=bool)
    result = {}
    for name, predict in (("persistence", lambda x: np.zeros((len(x), len(DAYS)))),
                          ("trees", point.predict)):
        magnitude = ExtraTreesRegressor(n_estimators=64, min_samples_leaf=16,
                                        random_state=926, n_jobs=1)
        magnitude.fit(scale_x, abs(predict(scale_x)-scale_y))

        def local_scale(x):
            return np.maximum(.5, magnitude.predict(x))

        error = predict(test)-test_y
        fixed = interval(predict(cal)-cal_y)
        scaled = interval((predict(cal)-cal_y)/local_scale(cal))*local_scale(test)
        for kind, radii, accepted in (
            ("fixed", fixed, everyone), ("adaptive", scaled, everyone),
            ("adaptive_selective", scaled, keep),
        ):
            result[f"{name}_{kind}"] = forecast_report(error, radii, groups, accepted)
    screens = {}
    for method in ("trees_fixed", "trees_adaptive", "trees_adaptive_selective"):
        baseline = "persistence_" + method.removeprefix("trees_")
        screens[method] = {
            "all_horizon_point_improvement": all(
                result[method]["all"][str(h)]["mae"] < result[baseline]["all"][str(h)]["mae"]
                for h in DAYS),
            "all_horizon_coverage": all(result[method]["all"][str(h)]["coverage"] >= .9
                                        for h in DAYS),
            "all_family_horizon_coverage": all(
                result[method][f][str(h)]["coverage"] is not None
                and result[method][f][str(h)]["coverage"] >= .9
                for f in DEVELOPMENT+HELD_OUT for h in DAYS),
        }
    return dict(synthetic=True, clinical=False, promoted=False,
                seeds=dict(point=921, scale=922, calibration=923, evaluation=924),
                partitions=dict(point=len(train), scale=len(scale_x), calibration=len(cal),
                                evaluation=len(test)), novelty_cutoff=float(cutoff),
                methods=result, screens=screens)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    encoded = json.dumps(run(), indent=2, allow_nan=False) + "\n"
    if args.out:
        with args.out.open("x", encoding="utf8") as stream:
            stream.write(encoded)
    else:
        print(encoded, end="")
