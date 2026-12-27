"""Synthetic shift challenge. Intervals fit on calibration profiles alone."""
import json
import math
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
from scripts.v5_twin_learning import DAYS, features

FAMILIES = ("stable", "rising", "falling", "seasonal", "step", "sparse", "outliers", "shift")


def panel(seed, count, families=FAMILIES):
    rng = np.random.default_rng(seed)
    t = np.arange(-90, 181)
    rows = []
    for family in families:
        for _ in range(count):
            slope = {"rising": .04, "falling": -.04}.get(family, 0.)
            y = rng.uniform(60, 120) + slope*t + rng.normal(0, 3 if family == "shift" else 1, len(t))
            if family in ("seasonal", "sparse", "outliers", "shift"):
                y += 4*np.sin(t/(8 if family == "shift" else 21)+rng.uniform(0, 6.28))
            if family == "step":
                y[t >= rng.integers(-40, 41)] += rng.choice([-8., 8.])
            if family == "outliers":
                y[rng.choice(91, 3, replace=False)] += 15
            keep = np.r_[0, np.sort(rng.choice(np.arange(1, 90),
                          15 if family == "sparse" else 68, replace=False)), 90]
            history = y[keep]
            rows.append((features(t[keep], history), y[90+np.array(DAYS)]-history[-1],
                         np.median(history[-5:])-history[-1]))
    return tuple(map(np.array, zip(*rows)))


def interval(errors):
    rank = math.ceil(.90*(len(errors)+1))
    if rank > len(errors) or not np.isfinite(errors).all():
        raise ValueError("insufficient calibration")
    return np.sort(np.abs(errors), axis=0)[rank-1]


def run():
    train, cal = (panel(seed, n, FAMILIES[:-1]) for seed, n in [(811, 400), (812, 200)])
    model = ExtraTreesRegressor(n_estimators=96, min_samples_leaf=8, random_state=813,
                                n_jobs=1).fit(*train[:2])
    test = panel(814, 500)
    report = {}
    for name, predict in (("persistence", lambda x, y, m: np.zeros_like(y)),
                          ("median5", lambda x, y, m: m[:, None]),
                          ("trees", lambda x, y, m: model.predict(x))):
        radius = interval(predict(*cal)-cal[1])
        errors = predict(*test)-test[1]
        report[name] = {}
        for tag, group in [("all", errors), *zip(FAMILIES, np.split(errors, len(FAMILIES)))]:
            report[name][tag] = {str(day): dict(n=len(e), mae=abs(e).mean(),
                median_absolute_error=np.median(abs(e)), rmse=np.sqrt(np.mean(e**2)),
                bias=e.mean(), coverage=np.mean(abs(e)<=r), width=2*r)
                for day, e, r in zip(DAYS, group.T, radius)}
    return dict(synthetic=True, promoted=False, train=len(train[0]), calibration=len(cal[0]),
                evaluation=len(test[0]), methods=report)


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
