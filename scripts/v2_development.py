"""Can out-of-fold Platt calibration improve Brier score without hiding ranking losses?"""

from pathlib import Path
import json, time
import numpy as np
import pandas as pd
from scipy.special import logit
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from threadpoolctl import threadpool_limits
from scripts.v170_nested import v, pipe
from scripts.v170_stats import summary


def fit():
    return pipe(
        ExtraTreesClassifier(
            n_estimators=120,
            min_samples_leaf=3,
            class_weight="balanced",
            random_state=170,
            n_jobs=1,
        )
    )


def transform(p):
    return logit(np.clip(p, 1e-6, 1 - 1e-6))[:, None]


def study(x, y, source):
    start = time.monotonic()
    groups = pd.util.hash_pandas_object(x, index=False).to_numpy()

    def split(idx, k):
        cv = StratifiedGroupKFold(k, shuffle=True, random_state=170)
        return list(cv.split(x.iloc[idx], y[idx], groups[idx]))

    pred = {
        key: np.empty(len(y)) for key in ["half", "raw", "calibrated", "one_missing"]
    }
    impact = []
    folds = []
    for tr, te in split(np.arange(len(y)), 5):
        v.require(not set(groups[tr]) & set(groups[te]), "overlap")
        a, b = x.iloc[tr], x.iloc[te]
        inner = split(tr, 4)
        scores = cross_val_predict(fit(), a, y[tr], cv=inner, method="predict_proba")[
            :, 1
        ]
        cal = LogisticRegression(C=1, max_iter=1000).fit(transform(scores), y[tr])
        half = np.concatenate([inner[i][1] for i in (0, 1)])
        pred["half"][te] = fit().fit(a.iloc[half], y[tr][half]).predict_proba(b)[:, 1]
        model = fit().fit(a, y[tr])
        p = pred["raw"][te] = model.predict_proba(b)[:, 1]
        pred["calibrated"][te] = cal.predict_proba(transform(p))[:, 1]
        # Measure perturbation of one feature selected from training data only.
        importance = model[-1].feature_importances_[: len(x.columns)]
        selected = int(importance.argmax())
        missing = b.copy().astype(float)
        missing[missing.columns[selected]] = np.nan
        pred["one_missing"][te] = model.predict_proba(missing)[:, 1]
        impact.append(importance.tolist())
        folds.append(
            dict(
                train=len(tr),
                half=len(half),
                test=len(te),
                masked=str(x.columns[selected]),
            )
        )
    return dict(
        source=source,
        features=list(x.columns),
        importance_by_fold=impact,
        folds=folds,
        scores={k: summary(y, p, 0.5, groups) for k, p in pred.items()},
        seconds=time.monotonic() - start,
    )


def run():
    _, s, c, a, b = v.public(4)
    v.require(
        s["sha256"] == v.ROWS["4"]["dataset_sha256"]
        and not v.keys(a[c]) & v.keys(b[c]),
        "source",
    )
    result = {"diabetes": study(a[c], a.target.to_numpy(), s["sha256"])}
    path = v.RAW / "tabular/heart_disease.csv"
    v.require(v.sha(path) == v.ROWS["19"]["dataset_sha256"], "heart")
    df = pd.read_csv(path, na_values="?")
    result["heart"] = study(
        df.iloc[:, :-1].astype(float), (df.target > 0).to_numpy(int), v.sha(path)
    )
    Path("ai/evaluation/v2/development.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
