"""Nested public UCI analysis. Only aggregate explanations and evaluation leave memory."""
import argparse
import json
from math import comb
from pathlib import Path

import numpy as np
import pandas as pd
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder
from threadpoolctl import threadpool_limits

from ai.train_heart_benchmark import load_site, SITES, FEATURES, NUMERIC, CATEGORICAL
from scripts.v5_study import select_cut, LIMIT, OUT, OLD
from scripts.v32_stats import report, contrast
from scripts.v167_policy import assess

REDUCED = ["age", "sex", "cp", "trestbps"]


def shapley(model, x, background):
    """Exact finite-background interventional Shapley decomposition in raw feature order."""
    names = list(x.columns)
    if (not 1 <= len(names) <= 7 or list(background.columns) != names or
            list(model.feature_names_in_) != names or list(model.classes_) != [0, 1]
            or x.empty or background.empty or not x.columns.is_unique):
        raise ValueError("feature or class mismatch")
    d = len(names)
    masks = (np.arange(2**d)[:, None] & (1 << np.arange(d))) != 0
    hybrids = np.where(masks[:, None, None, :], x.to_numpy()[None, :, None, :],
                       background.to_numpy()[None, None, :, :])
    rows = pd.DataFrame(hybrids.reshape(-1, d), columns=names)
    p = model.predict_proba(rows)[:, 1].reshape(len(masks), len(x), len(background)).mean(2)
    if not np.all((0 <= p) & (p <= 1)):
        raise ValueError("nonfinite or invalid output")
    values = np.zeros(x.shape)
    for j in range(d):
        for i in np.flatnonzero(~masks[:, j]):
            values[:, j] += (p[i + 2**j] - p[i]) / (d * comb(d-1, int(masks[i].sum())))
    error = np.abs(values.sum(1) + p[0] - model.predict_proba(x)[:, 1])
    if not np.all(error < 1e-10):
        raise ValueError("attribution reconstruction failed")
    return values, float(error.max())


def explain(model, train, test):
    refs = train.sample(16, random_state=506)
    a, err_a = shapley(model, test.iloc[:24], refs.iloc[:8])
    b, err_b = shapley(model, test.iloc[:24], refs.iloc[8:])
    return dict(n=len(a), max_error=max(err_a, err_b),
                mean_absolute=dict(zip(train.columns, np.mean(abs(a), axis=0))),
                mean_signed=dict(zip(train.columns, a.mean(axis=0))),
                mean_absolute_background_change=float(abs(a-b).mean()),
                top_feature_changes=int((abs(a).argmax(1) != abs(b).argmax(1)).sum()))


def split(site, groups, key):
    held = site == key
    train = ~held & ~np.isin(groups, groups[held])
    if not held.any() or not train.any() or np.intersect1d(groups[train], groups[held]).size:
        raise ValueError("invalid site split")
    return train, held


def fit(x, y):
    if set(y) != {0, 1}:
        raise ValueError("absent training class")
    prep = ColumnTransformer([
        ("continuous", SimpleImputer(strategy="median"), [k for k in NUMERIC if k in x]),
        ("codes", OneHotEncoder(handle_unknown="ignore", sparse_output=False),
         [k for k in CATEGORICAL if k in x]),
    ])
    return make_pipeline(prep, ExtraTreesClassifier(n_estimators=128, min_samples_leaf=8,
                         random_state=506, n_jobs=1)).fit(x, y)


def inner(x, y, site, groups):
    pred = np.full(len(y), np.nan)
    losses = {}
    for name in np.unique(site):
        train, val = split(site, groups, name)
        model = fit(x[train], y[train])
        pred[val] = model.predict_proba(x[val])[:, 1]
        losses[str(name)] = float(np.mean((pred[val]-y[val])**2))
    cutoff, margin = select_cut(y, pred, site, LIMIT[9])
    return dict(brier=losses, worst=max(losses.values()), margin=margin, cutoff=cutoff)


def study(folder):
    old = json.loads((OLD/"sites.json").read_text())
    frames = []
    for name in SITES:
        frame, source = load_site(name, local=folder/f"processed.{name}.data")
        if source["sha256"] != old[name]["source"]["sha256"]:
            raise ValueError("site archive drift")
        frames.append(frame.assign(site=name))
    data = pd.concat(frames, ignore_index=True)
    x = data[FEATURES].astype(float)
    g = pd.util.hash_pandas_object(x[REDUCED], index=False).to_numpy()
    site, y = data.site.to_numpy(), data.target.to_numpy()
    results = {}
    for name in SITES:
        train, test = split(site, g, name)
        losses = {k:inner(x.loc[train, cols], y[train], site[train], g[train])
                  for k, cols in (("reduced", REDUCED), ("all", FEATURES))}
        selected = min(losses, key=lambda k: losses[k]["worst"])
        row = dict(selected=selected, excluded=int((~train & ~test).sum()), inner=losses)
        scores = {}
        for arm, cols in (("reduced", REDUCED), ("all", FEATURES)):
            u, v = x.loc[train, cols], x.loc[test, cols]
            model = fit(u, y[train])
            p = scores[arm] = model.predict_proba(v)[:, 1]
            metrics = report(y[test], p, g[test], losses[arm]["cutoff"])
            row[arm] = dict(metrics=metrics, failures=assess(9, metrics),
                            explanation=explain(model, u, v))
        comparison = contrast(y[test], scores["all"], scores["reduced"], g[test])
        row["reduced_minus_all"] = {k:comparison[k] for k in ("delta_auc", "paired_ci")}
        results[name] = row
    return dict(independent=False, seed=506, sklearn=sklearn.__version__, sites=results,
                selected_screen_pass=all(not r[r["selected"]]["failures"] for r in results.values()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, default=OUT/"site_transfer.json")
    args = parser.parse_args()
    with threadpool_limits(1):
        result = study(args.folder)
    output = json.dumps(result, indent=2, allow_nan=False, default=lambda v: v.tolist())
    with args.out.open("x") as out:
        out.write(output+"\n")
