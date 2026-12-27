"""Development-only grouped logit stack using cached public CKD and ILPD."""
import argparse
from pathlib import Path
import json

import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler
from threadpoolctl import threadpool_limits

from scripts.phase22_tabular import load_task, split_task
from scripts.v5_study import evaluate, transform, select_cut, IDS, LIMIT, OUT, OLD


def panel(task, folder):
    if task not in ("ckd", "liver"):
        raise ValueError("unknown panel")
    frame, columns, source, groups = load_task(task, folder)
    old = json.loads((OLD/(task+".json")).read_text())["quality"]
    if source["sha256"] != old["source"]:
        raise ValueError("source drift")
    train, held = train_test_split(np.arange(len(frame)), test_size=.25,
                                   stratify=frame.target, random_state=42)
    _, _, earlier = split_task(task, frame, columns, groups)
    index = train[~np.isin(train, earlier)]
    keys = pd.util.hash_pandas_object(frame[columns], index=False).to_numpy()
    if np.intersect1d(keys[index], keys[np.r_[held, earlier]]).size or len(index) != old["n"]:
        raise ValueError("historical exclusions changed")
    x = transform(task, frame.iloc[index][columns])
    if task == "ckd":
        x = x[["age", "bp", "htn", "dm", "cad"]]
    return x, frame.target.to_numpy(int)[index], source["sha256"]


def folds(y, g, count, seed):
    cv = list(StratifiedGroupKFold(count, shuffle=True, random_state=seed).split(y, y, g))
    for train, test in cv:
        if np.intersect1d(g[train], g[test]).size or any(set(y[i]) != {0, 1} for i in (train, test)):
            raise ValueError("invalid grouped split")
    return cv


def logits(p):
    if not np.all((p >= 0) & (p <= 1)):
        raise ValueError("invalid score")
    p = np.clip(p, .001, .999)
    return np.log(p/(1-p))


def predict(x, y, g, test, model_id):
    inner = folds(y, g, 4, 501)
    models = [
        make_pipeline(SimpleImputer(strategy="median"), RobustScaler(),
                      LogisticRegression(C=.25, max_iter=1000)),
        make_pipeline(SimpleImputer(strategy="median"),
                      ExtraTreesClassifier(n_estimators=96, min_samples_leaf=6, random_state=507)),
    ]
    oof = np.column_stack([cross_val_predict(m, x, y, cv=inner, method="predict_proba")[:, 1]
                           for m in models])
    predictions = np.column_stack([m.fit(x, y).predict_proba(test)[:, 1] for m in models])
    meta = LogisticRegression(C=1, max_iter=1000).fit(logits(oof), y)
    oof[:, 1] = meta.predict_proba(logits(oof))[:, 1]
    predictions[:, 1] = meta.predict_proba(logits(predictions))[:, 1]
    cuts = [select_cut(y, score, np.zeros_like(y), LIMIT[model_id])[0] for score in oof.T]
    return predictions, cuts


def paired(y, scores, cuts, groups):
    _, index = np.unique(groups, return_inverse=True)
    n = index.max()+1
    rng = np.random.default_rng(507)
    positive = y == 1
    decisions = scores >= cuts
    delta = decisions[:, 1].astype(int)-decisions[:, 0].astype(int)
    error = (scores-y[:, None])**2

    def sample(w):
        values = [np.average(delta[positive], weights=w[positive]),
                  np.average(-delta[~positive], weights=w[~positive]),
                  np.average(error[:, 1]-error[:, 0], weights=w)]
        values.append(roc_auc_score(y, scores[:, 1], sample_weight=w) -
                      roc_auc_score(y, scores[:, 0], sample_weight=w))
        return values

    draws = []
    for _ in range(500):
        w = np.bincount(rng.integers(0, n, n), minlength=n)[index]
        if w[positive].sum() and w[~positive].sum():
            draws.append(sample(w))
    limits = np.quantile(draws, [.025, .975], axis=0).T
    return {k:dict(delta=v, ci95=interval, valid=len(draws)) for k, v, interval in
            zip(("sensitivity", "specificity", "brier", "auroc"), sample(np.ones(len(y))), limits)}


def study(task, folder):
    x, y, sha = panel(task, folder)
    g = pd.util.hash_pandas_object(x, index=False).to_numpy()
    scores = np.full((len(x), 2), np.nan)
    cuts = np.full_like(scores, np.nan)
    log = []
    for a, b in folds(y, g, 5, 500):
        scores[b], cuts[b] = predict(x.iloc[a], y[a], g[a], x.iloc[b], IDS[task])
        log.append(dict(training=len(a), held=len(b), cutoffs=cuts[b[0]]))
    changes = paired(y, scores, cuts, g)
    result = dict(source=sha, features=list(x), groups=len(set(g)), folds=log, paired=changes)
    for i, name in enumerate(("logistic", "stack")):
        result[name] = evaluate(IDS[task], y, scores[:, i], g, cuts[:, i])
        ages = {}
        for label, mask in (("under60", x.age < 60), ("60plus", x.age >= 60), ("missing", x.age.isna())):
            idx = mask.to_numpy()
            ages[label] = dict(n=int(idx.sum()), positive=int(y[idx].sum()))
            if set(y[idx]) == {0, 1}:
                metrics = evaluate(IDS[task], y[idx], scores[idx, i], g[idx], cuts[idx, i])
                ages[label].update({k:metrics["decisions"][k] for k in
                                    ("sensitivity", "specificity", "fp", "fn")})
                ages[label].update({k:metrics["probability_at_half"][k] for k in ("auroc", "brier")})
        result[name]["age"] = ages
    result["advance"] = (not result["stack"]["failures"] and changes["brier"]["delta"] <= 0
                         and all(changes[k]["delta"] > 0 for k in ("sensitivity", "specificity")))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--out", type=Path, default=OUT/"grouped_stack.json")
    args = parser.parse_args()
    with threadpool_limits(1):
        result = {key:study(key, args.folder) for key in ("ckd","liver")}
    result.update(independent=False, sklearn=sklearn.__version__, clinical=False)
    data = json.dumps(result, indent=2, allow_nan=False, default=lambda x:x.tolist())
    with args.out.open("x") as out:
        out.write(data+"\n")
