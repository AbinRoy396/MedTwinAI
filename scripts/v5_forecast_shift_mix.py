"""Synthetic mixed-family calibration and delayed-jump challenge."""
import argparse
import json
from pathlib import Path
import numpy as np
from threadpoolctl import threadpool_limits
from scripts.v5_forecast_adaptive import DEVELOPMENT, HELD_OUT, panel, history_features
from scripts.v5_forecast_cqr import quantile_predictions, conformal_score, describe
from scripts.v5_forecast_stress import interval
from scripts.v5_twin_learning import DAYS

FAMILIES = DEVELOPMENT + HELD_OUT


def delayed_jump(seed, count):
    rng = np.random.default_rng(seed)
    t = np.arange(-90, 181)
    x, y = [], []
    for _ in range(count):
        values = rng.uniform(60, 120) + rng.normal(0, 1, len(t))
        values[t >= 45] += rng.choice([-12., 12.])
        keep = np.r_[0, np.sort(rng.choice(np.arange(1, 90), 68, replace=False)), 90]
        x.append(history_features(t[keep], values[keep]))
        y.append(values[90+np.array(DAYS)]-values[90])
    return np.array(x), np.array(y)


def run():
    train, y, _ = panel(1001, 200, FAMILIES)
    cal, yc, _ = panel(1002, 120, FAMILIES)
    test, yt, groups = panel(1003, 250, FAMILIES)
    late, yl = delayed_jump(1004, 250)
    test, yt = np.vstack((test, late)), np.vstack((yt, yl))
    groups = np.r_[groups, np.repeat("delayed_jump", len(late))]
    (cp, cl, cu), (p, lo, hi) = quantile_predictions(train, y, cal, test)
    q = interval(conformal_score(yc, cl, cu))
    radius = interval(yc)
    methods = {}
    for name, pred, lower, upper in (
        ("persistence", np.zeros_like(yt), np.broadcast_to(-radius, yt.shape), np.broadcast_to(radius, yt.shape)),
        ("quantile", p, lo-q, hi+q),
    ):
        methods[name] = {}
        for group in ("all", *FAMILIES, "delayed_jump"):
            mask = np.ones(len(yt), dtype=bool) if group == "all" else groups == group
            methods[name][group] = {str(h): describe(yt[mask, j], pred[mask, j], lower[mask, j],
                                    upper[mask, j], np.ones(mask.sum(), dtype=bool))
                                    for j, h in enumerate(DAYS)}
    a, b = methods["quantile"], methods["persistence"]
    screens = dict(all_family_coverage=all(a[g][str(h)]["coverage"] >= .9
                                           for g in (*FAMILIES, "delayed_jump") for h in DAYS),
                   lower_mae=all(a["all"][str(h)]["mae"] < b["all"][str(h)]["mae"] for h in DAYS),
                   lower_interval_score=all(a["all"][str(h)]["interval_score"] < b["all"][str(h)]["interval_score"] for h in DAYS),
                   width_no_worse=all(a["all"][str(h)]["width"] <= b["all"][str(h)]["width"] for h in DAYS))
    return dict(synthetic=True, promoted=False, train=len(train), calibration=len(cal), evaluation=len(test),
                screens=screens, methods=methods)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    with threadpool_limits(1):
        result = run()
    with args.out.open("x", encoding="utf8") as out:
        json.dump(result, out, indent=2, allow_nan=False, default=lambda x:x.tolist())
        out.write("\n")
