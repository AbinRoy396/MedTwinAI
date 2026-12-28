"""Locked public diabetes development comparison with fold-local missingness."""
import argparse
import json
from pathlib import Path
from time import perf_counter
import warnings

import numpy as np
import pandas as pd
import sklearn
from sklearn.impute import SimpleImputer
from sklearn.exceptions import ConvergenceWarning
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import RobustScaler
from threadpoolctl import threadpool_limits

from scripts.v5_candidate import default_source, local_development, profile_keys
from scripts.v5_evidence import read
from scripts.v5_grouped_stack import folds, paired
from scripts.v5_study import evaluate, select_cut, LIMIT


def candidates():
    return (
        make_pipeline(SimpleImputer(strategy="median"), RobustScaler(),
                      LogisticRegression(C=.25, max_iter=1000)),
        make_pipeline(SimpleImputer(strategy="median", add_indicator=True), RobustScaler(),
                      LogisticRegression(C=.15, penalty="elasticnet", solver="saga",
                                         l1_ratio=.25, random_state=511, max_iter=3000)),
    )


def study(path):
    pin = read("candidate")
    source, cols, train, held = local_development(path, pin["source"])
    if cols != pin["features"] or len(train) != pin["n"] or profile_keys(train[cols]) & profile_keys(held[cols]):
        raise ValueError("development split mismatch")
    x = train[cols].astype(float)
    y = train.target.to_numpy(int)
    groups = pd.util.hash_pandas_object(x, index=False).to_numpy()
    predictions = np.empty((len(x), 2))
    cuts = np.empty_like(predictions)
    timings = np.zeros((2, 2))
    convergence = [0, 0]
    for a, b in folds(y, groups, 5, 500):
        inner = folds(y[a], groups[a], 4, 501)
        for j, model in enumerate(candidates()):
            start = perf_counter()
            with warnings.catch_warnings(record=True) as observed:
                warnings.simplefilter("always", ConvergenceWarning)
                oof = cross_val_predict(model, x.iloc[a], y[a], cv=inner, method="predict_proba")[:, 1]
                cut, _ = select_cut(y[a], oof, np.zeros(len(a)), LIMIT[4])
                model.fit(x.iloc[a], y[a])
            convergence[j] += sum(issubclass(w.category, ConvergenceWarning) for w in observed)
            timings[j, 0] += perf_counter()-start
            start = perf_counter()
            predictions[b, j] = model.predict_proba(x.iloc[b])[:, 1]
            timings[j, 1] += perf_counter()-start
            cuts[b, j] = cut
    changes = paired(y, predictions, cuts, groups)
    result = {}
    for j, name in enumerate(("logistic", "missingness_elastic_net")):
        result[name] = evaluate(4, y, predictions[:, j], groups, cuts[:, j])
        result[name]["training_seconds"] = float(timings[j, 0])
        result[name]["outer_prediction_seconds"] = float(timings[j, 1])
        result[name]["convergence_warnings"] = convergence[j]
    advance = not result["missingness_elastic_net"]["failures"] and changes["brier"]["delta"] <= 0 and all(
        changes[k]["delta"] >= 0 for k in ("sensitivity", "specificity"))
    advance = advance and convergence[1] == 0
    return dict(n=len(x), source=source["sha256"], sklearn=sklearn.__version__,
                independent=False, clinical=False, advance=bool(advance), promoted=False,
                methods=result, paired=changes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=default_source())
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    with threadpool_limits(1):
        result = study(args.source)
    encoded = json.dumps(result, indent=2, allow_nan=False, default=lambda x:x.tolist())
    with args.out.open("x", encoding="utf8") as out:
        out.write(encoded+"\n")
