"""Nested development only. Recheck frozen v164 heart candidates separately."""

import hashlib
import io
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from scripts.v163 import (
    CACHE,
    RAW,
    D,
    keys,
    load_task,
    positive,
    public,
    read,
    sha,
    split_task,
)
from scripts.v164 import score, verified
from scripts.v164_fetch import ROOT as OLD
from scripts.v165_fetch import ROOT

DEST = Path("ai/evaluation/v17")


def train(key, x, y):
    groups = pd.util.hash_pandas_object(x, index=False).to_numpy()
    cv = StratifiedGroupKFold(4, shuffle=True, random_state=170)
    pipe = make_pipeline(
        SimpleImputer(add_indicator=True), StandardScaler(), LogisticRegression()
    )
    grid = [
        {
            "logisticregression": [LogisticRegression(max_iter=2000, random_state=170)],
            "logisticregression__C": [0.03, 0.3, 1.0],
        },
        {
            "logisticregression": [
                ExtraTreesClassifier(
                    n_estimators=120, min_samples_leaf=4, n_jobs=1, random_state=170
                ),
                HistGradientBoostingClassifier(
                    max_iter=60,
                    max_leaf_nodes=5,
                    early_stopping=False,
                    random_state=170,
                ),
            ]
        },
    ]
    search = GridSearchCV(
        pipe, grid, scoring="neg_brier_score", cv=cv, error_score="raise", n_jobs=1
    )
    p = np.zeros(len(x))
    choices = []
    for a, b in cv.split(x, y, groups):
        if set(groups[a]) & set(groups[b]):
            raise ValueError("Predictor overlap")
        search.fit(x.iloc[a], y[a], groups=groups[a])
        p[b] = search.predict_proba(x.iloc[b])[:, 1]
        choices.append(repr(search.best_estimator_[-1]))
    search.fit(x, y, groups=groups)
    path = ROOT / f"v17_{key}.joblib"
    joblib.dump(
        {
            "model": search.best_estimator_,
            "features": list(x),
            "threshold": 0.5,
            "version": path.stem,
        },
        path,
    )
    restored = joblib.load(path)
    stream = io.BytesIO()
    joblib.dump(restored, stream)
    np.testing.assert_array_equal(positive(restored, x), search.predict_proba(x)[:, 1])
    return {
        "artifact": path.name,
        "sha256": sha(path),
        "reserialized_sha256": hashlib.sha256(stream.getvalue()).hexdigest(),
        "round_trip_scores_equal": True,
        "outer_choices": choices,
        "final": repr(restored["model"][-1]),
        "inner_brier": (-search.cv_results_["mean_test_score"]).tolist(),
        "metrics": score(y, p, 0.5, "row"),
        "development_only": True,
        "group_overlap": 0,
    }


def run():
    ROOT.mkdir(exist_ok=True)
    DEST.mkdir(exist_ok=True)
    prior = read("ai/evaluation/v164/recovery.json")
    results = {}
    for i, key in [(1, "ckd"), (4, "diabetes"), (10, "liver")]:
        _, src, c, a, b = public(i)
        if i == 10:
            u, features, _, g = load_task("liver", D)
            _, _, test = split_task("liver", u, features, g)
            a = a[
                ~pd.util.hash_pandas_object(a[c], index=False).isin(
                    keys(u.iloc[test][c])
                )
            ]
        if src["sha256"] != prior[key]["source_sha256"] or keys(a[c]) & keys(b[c]):
            raise ValueError("Development source mismatch")
        results[key] = train(key, a[c], a.target.to_numpy())
        results[key].update(parent=[i], dataset=src["sha256"])
    path = RAW / "tabular/heart_disease.csv"
    if sha(path) != prior["heart"]["source_sha256"]:
        raise ValueError("Cleveland changed")
    f = pd.read_csv(path, na_values="?")
    c = list(f.columns[:-1])
    x = f[c].astype(float)
    results["heart"] = train("heart", x, f.target.to_numpy())
    results["heart"].update(parent=[9, 19], dataset=sha(path))
    seen = keys(x)
    sites = {}
    for site in ["switzerland", "va"]:
        file = CACHE / f"processed.{site}.data"
        if sha(file) != prior["heart"]["independent"][site]["sha256"]:
            raise ValueError("External site changed")
        b = pd.read_csv(file, names=f.columns, na_values="?").dropna(subset=["target"])
        b[["chol", "trestbps"]] = b[["chol", "trestbps"]].replace(0, np.nan)
        b = b.drop_duplicates(c, keep=False)
        b = b[~pd.util.hash_pandas_object(b[c].astype(float), index=False).isin(seen)]
        z = b[c].astype(float)
        seen.update(keys(z))
        y = (b.target > 0).to_numpy(int)
        sites[site] = {}
        for key in ["heart", "hgb"]:
            r = prior[key]
            p = positive(verified(OLD / r["artifact"], r["sha256"]), z)
            m = score(y, p, 0.5, "row")
            if m["score_sha256"] != r["independent"][site]["candidate"]["score_sha256"]:
                raise ValueError("Frozen candidate replay mismatch")
            sites[site][key] = {"all": m}
            for name, mask in {
                "under60": z.age < 60,
                "60plus": z.age >= 60,
                "sex0": z.sex == 0,
                "sex1": z.sex == 1,
            }.items():
                sites[site][key][name] = (
                    score(y[mask], p[mask], 0.5, "row")
                    if min(np.bincount(y[mask], minlength=2)) >= 5
                    else {"suppressed": "fewer than five observations in a class"}
                )
    (DEST / "experiments.json").write_text(
        json.dumps(
            {"development": results, "v164_replay": sites},
            indent=2,
            allow_nan=False,
            default=lambda o: o.tolist(),
        )
        + "\n"
    )


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
