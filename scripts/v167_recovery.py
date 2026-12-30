"""Train on development only, freeze before exposed-site stress tests."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from threadpoolctl import threadpool_limits

from scripts import v164 as v
from scripts.v167_replay import PRIVATE as ROOT, OUT


def forest():
    return RandomForestClassifier(n_estimators=300, min_samples_leaf=3,
                                  class_weight="balanced", random_state=167, n_jobs=1)


def run():
    dest = OUT
    v.ROOT = ROOT
    results = {}
    for i, key in [(1, "ckd"), (4, "diabetes"), (10, "liver")]:
        _, src, c, a, b = v.public(i)
        if i == 10:
            f, features, _, g = v.load_task("liver", v.D)
            _, _, t = v.split_task("liver", f, features, g)
            a = a[
                ~pd.util.hash_pandas_object(a[c], index=False).isin(
                    v.keys(f.iloc[t][c])
                )
            ]
        if (
            v.keys(a[c]) & v.keys(b[c])
            or src["sha256"] != v.ROWS[str(i)]["dataset_sha256"]
        ):
            raise ValueError("Development changed")
        results[key] = v.fit(
            "167_" + key,
            a[c],
            a.target.to_numpy(),
            forest(),
            pd.util.hash_pandas_object(a[c], index=False).to_numpy(),
        )
        results[key].update(
            parent=i,
            dataset=src["sha256"],
            external="Unavailable. Previously exposed source.",
        )
    results["cxr"] = {
        "parent": 3,
        "status": "No authorized training images. Validation images excluded.",
    }
    source = v.RAW / "tabular/heart_disease.csv"
    if v.sha(source) != v.ROWS["19"]["dataset_sha256"]:
        raise ValueError("Cleveland changed")
    f = pd.read_csv(source, na_values="?")
    c = list(f.columns[:-1])
    x = f[c].astype(float)
    heart = results["heart"] = v.fit(
        "167_heart", x, (f.target > 0).to_numpy(int), forest(),
        pd.util.hash_pandas_object(x, index=False).to_numpy())
    heart.update(parents=[9,19], dataset=v.sha(source), scope="Previously examined sites")
    obj = v.verified(ROOT / heart["artifact"], heart["sha256"])
    seen = v.keys(f[c].astype(float))
    sites = {}
    for site in ["switzerland", "va"]:
        path = v.CACHE / f"processed.{site}.data"
        if v.sha(path) != v.PINS["heart"][site]:
            raise ValueError("Site changed")
        b = pd.read_csv(path, names=f.columns, na_values="?").dropna(subset=["target"])
        b[["chol", "trestbps"]] = b[["chol", "trestbps"]].replace(0, np.nan)
        b = b.drop_duplicates(c, keep=False)
        b = b[~pd.util.hash_pandas_object(b[c].astype(float), index=False).isin(seen)]
        z = b[c].astype(float)
        seen.update(v.keys(z))
        y = (b.target > 0).to_numpy(int)
        sites[site] = {
            "sha256": v.sha(path),
            "feature_overlap": 0,
            "patient_overlap": None,
            "candidate": v.score(y, v.positive(obj, z), 0.5, "row"),
        }
        for i in (9, 19):
            old = v.original(i)
            imp = old["imputer"]
            x = old["scaler"].transform(imp.transform(z[list(imp.feature_names_in_)]))
            sites[site][str(i)] = v.score(y, v.positive(old, x), 0.5, "row")
    for name, d in [
        ("external_validation", sites),
        ("model_recovery_experiments", results),
    ]:
        (dest / (name + ".json")).write_text(
            json.dumps(d, indent=2, allow_nan=False, default=lambda x: x.tolist())
            + "\n"
        )


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
