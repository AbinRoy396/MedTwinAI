"""Nested development estimates for four source-specific models. No final-test selection."""

import json
from pathlib import Path
import numpy as np
import pandas as pd
import joblib
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits
from scripts import v164 as v
from scripts.v169_recovery import pipe
from scripts.v167_policy import LIMIT, assess
from scripts.v170_fetch import ROOT

OUT = Path("ai/evaluation/v170")


def choose(x, y, g, i):
    folds = list(StratifiedGroupKFold(4, shuffle=True, random_state=170).split(x, y, g))
    bank = dict(
        lr=pipe(LogisticRegression(C=0.25, max_iter=2000, class_weight="balanced")),
        trees=pipe(
            ExtraTreesClassifier(
                n_estimators=120,
                min_samples_leaf=3,
                class_weight="balanced",
                random_state=170,
                n_jobs=1,
            )
        ),
        hist=pipe(
            HistGradientBoostingClassifier(
                max_iter=60, max_leaf_nodes=7, early_stopping=False, random_state=170
            )
        ),
    )
    results = {}
    for name, model in bank.items():
        p = cross_val_predict(model, x, y, cv=folds, method="predict_proba")[:, 1]

        def rank(t):
            return min(
                (p[y == 1] >= t).mean() - LIMIT[i][0],
                (p[y == 0] < t).mean() - LIMIT[i][1],
            )

        cut = max(np.arange(1, 100) / 100, key=rank)
        m = v.score(y, p, cut, "row")
        results[name] = (not assess(i, m), rank(cut), -m["brier"], cut)
    key = max(results, key=results.get)
    return key, bank[key].fit(x, y), results[key][-1]


def run(i, key, x, y, source):
    groups = pd.util.hash_pandas_object(x, index=False).to_numpy()
    splits = StratifiedGroupKFold(5, shuffle=True, random_state=170)
    p = np.empty(len(y))
    calls = np.empty(len(y), bool)
    selected = []
    for a, b in splits.split(x, y, groups):
        v.require(not set(groups[a]) & set(groups[b]), "profile overlap")
        name, model, cut = choose(x.iloc[a], y[a], groups[a], i)
        p[b] = model.predict_proba(x.iloc[b])[:, 1]
        calls[b] = p[b] >= cut
        selected.append(dict(model=name, threshold=cut, n=len(b)))
    # Rank and calibration use original OOF probabilities. Calls use the fold cutoff.
    m = v.score(y, p, 0.5, "row")
    hard = v.score(y, calls.astype(float), 0.5, "row")
    for k in (
        "auroc",
        "auprc",
        "brier",
        "ece_10_bins",
        "mean_probability",
        "score_range",
        "score_sha256",
    ):
        hard[k] = m[k]
    hard["threshold"] = None
    name, model, t = choose(x, y, groups, i)
    path = ROOT / (key + "_nested.joblib")
    joblib.dump(dict(model=model, features=list(x.columns), threshold=t), path)
    np.savez(ROOT / (key + "_nested.npz"), scores=p, truth=y, calls=calls)
    return dict(
        parent=i,
        source_sha256=source,
        selected=selected,
        nested=hard,
        final=name,
        threshold=t,
        artifact_sha256=v.sha(path),
        patient_keys=False,
        exposure="development only",
        failures=assess(i, hard),
    )


def main():
    result = {}
    for i, key in [(1, "ckd"), (4, "diabetes"), (10, "liver"), (9, "heart")]:
        if i == 9:
            path = v.RAW / "tabular/heart_disease.csv"
            df = pd.read_csv(path, na_values="?")
            x, y, source = (
                df.iloc[:, :-1].astype(float),
                (df.target > 0).to_numpy(int),
                v.sha(path),
            )
            v.require(source == v.ROWS["19"]["dataset_sha256"], "source")
        else:
            _, s, c, a, b = v.public(i)
            source = s["sha256"]
            v.require(source == v.ROWS[str(i)]["dataset_sha256"], "source")
            if i in (1, 10):
                f, cols, _, g = v.load_task(key, v.D)
                _, _, test = v.split_task(key, f, cols, g)
                a = a[
                    ~pd.util.hash_pandas_object(a[c], index=False).isin(
                        v.keys(f.iloc[test][c])
                    )
                ]
            v.require(not v.keys(a[c]) & v.keys(b[c]), "holdout")
            x, y = a[c], a.target.to_numpy()
        result[key] = run(i, key, x, y, source)
        print(key, result[key]["nested"]["accuracy"], flush=True)
        (OUT / "nested.json").write_text(
            json.dumps(result, indent=2, allow_nan=False, default=lambda x: x.tolist())
            + "\n"
        )


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    with threadpool_limits(1):
        main()
