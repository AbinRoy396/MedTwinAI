"""Synthetic-only direct forecasts. No clinical or runtime model registration."""
import json

import numpy as np
from sklearn.linear_model import Ridge

DAYS = (7, 30, 60, 90, 180)


def features(days, values):
    """Time-weighted history bins relative to last observed day, with no future input."""
    t, x = np.asarray(days), np.asarray(values)
    if (t.ndim != 1 or x.shape != t.shape or len(t) < 10 or not np.isfinite(t).all()
            or not np.isfinite(x).all() or np.any(np.diff(t) <= 0) or t[-1]-t[0] < 60):
        raise ValueError("invalid trajectory")
    ages = t[-1] - t
    return [np.average(x-x[-1], weights=np.exp(-.5*((ages-lag)/6)**2))
            for lag in range(0, 91, 10)]


def sample(seed, n, shifted=False):
    rng = np.random.default_rng(seed)
    rows, outcomes = [], []
    t = np.arange(271)
    for _ in range(n):
        period = rng.uniform(9, 15) if shifted else rng.uniform(19, 27)
        x = (rng.uniform(60,120) + rng.uniform(-.04,.04)*t
             + 4*np.sin(t/period+rng.uniform(0,2*np.pi)) + rng.normal(0,1.5,len(t)))
        observed = np.flatnonzero(rng.random(91) > .2)
        rows.append(features(t[observed], x[observed]))
        outcomes.append(x[observed[-1]+np.array(DAYS)] - x[observed[-1]])
    return np.array(rows), np.array(outcomes)


def experiment():
    model = Ridge(alpha=100).fit(*sample(531, 2000))
    x, y = sample(532, 500)
    result = dict(synthetic=True, promoted=False, train=2000, calibration=500, per_panel=1000)
    for name, predict in (("persistence", lambda z: np.zeros((len(z), len(DAYS)))),
                          ("ridge", model.predict)):
        # 451st absolute residual for nominal 90% split conformal coverage.
        radius = np.sort(abs(predict(x)-y), axis=0)[450]
        result[name] = {}
        for panel, seed in (("matched", 533), ("shift", 534)):
            test, target = sample(seed, 1000, panel == "shift")
            err = predict(test)-target
            result[name][panel] = {str(h): dict(mae=abs(e).mean(), bias=e.mean(),
                    rmse=np.sqrt((e**2).mean()), radius=r, coverage=(abs(e)<=r).mean())
                    for h, e, r in zip(DAYS, err.T, radius)}
    return result



def stress_replay():
    """Exploratory recovery after the frequency shift failure, using new synthetic seeds."""
    from sklearn.ensemble import ExtraTreesRegressor

    def mixed(seed, n):
        a, b = sample(seed, n), sample(seed+1, n, True)
        return tuple(np.vstack(pair) for pair in zip(a, b))

    x, y = mixed(601, 1500)
    candidate = ExtraTreesRegressor(n_estimators=96, min_samples_leaf=8, random_state=605,
                                   n_jobs=1).fit(x, y)
    cx, cy = mixed(603, 500)
    report = dict(synthetic=True, promoted=False, train=len(y), calibration=len(cy), panels={})
    for name, predict in (("persistence", lambda z: np.zeros((len(z), len(DAYS)))),
                          ("trees", candidate.predict)):
        radius = np.sort(abs(predict(cx)-cy), axis=0)[900]
        for panel, seed in (("matched", 606), ("shift", 607)):
            test, target = sample(seed, 1000, panel == "shift")
            err = predict(test)-target
            report["panels"].setdefault(panel, {})[name] = {
                str(h): dict(n=len(e), mae=abs(e).mean(), bias=e.mean(),
                             rmse=np.sqrt((e**2).mean()), radius=r, coverage=(abs(e)<=r).mean())
                for h, e, r in zip(DAYS, err.T, radius)}
    return report


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--recovery", action="store_true")
    print(json.dumps(stress_replay() if parser.parse_args().recovery else experiment(),
                     indent=2, allow_nan=False))
