"""V2 exploratory diagnostics. No fitting on replication or benchmark panels."""

import time
from pathlib import Path
import json
import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedGroupKFold, cross_val_predict
from sklearn.linear_model import LogisticRegression
from scipy.stats import binomtest
from threadpoolctl import threadpool_limits
from scripts.v170_nested import v, pipe
from scripts.v170_fetch import ROOT, cohort
from scripts.v170_stats import ratios

OUT = Path("ai/evaluation/v2")


def metrics(y, p, t):
    y = np.asarray(y, int)
    m = ratios(y, p, t, np.ones(len(y)))
    m.update(
        n=len(y),
        positives=int(y.sum()),
        fn=int(((y == 1) & (p < t)).sum()),
        fp=int(((y == 0) & (p >= t)).sum()),
    )
    return m


def tabular(i, key):
    _, s, c, a, b = v.public(i)
    f, cols, _, g = v.load_task(key, v.D)
    _, _, test = v.split_task(key, f, cols, g)
    a = a[~pd.util.hash_pandas_object(a[c], index=False).isin(v.keys(f.iloc[test][c]))]
    v.require(
        not v.keys(a[c]) & v.keys(b[c])
        and s["sha256"] == v.ROWS[str(i)]["dataset_sha256"],
        "source",
    )
    x, y = a[c], a.target.to_numpy()
    print(key, list(c), flush=True)
    groups = pd.util.hash_pandas_object(x, index=False).to_numpy()
    folds = list(
        StratifiedGroupKFold(5, shuffle=True, random_state=170).split(x, y, groups)
    )
    result = dict(
        source=s["sha256"],
        features=list(c),
        missing=x.isna().sum().to_dict(),
        folds=[len(b) for _, b in folds],
    )
    bank = {"baseline": x, "missing": x.isna().astype(float), "permutation": x}
    if i == 10:
        bank["log"] = np.log1p(x)
        bank["omit_bilirubin"] = x.drop(columns=list(c[2:4]))
    else:
        bank["without_key_labs"] = x.drop(
            columns=[k for k in c if k in ["al", "sc", "bu", "sg", "su"]]
        )
    for name, data in bank.items():
        labels = (
            np.random.default_rng(201).permutation(y) if name == "permutation" else y
        )
        p = cross_val_predict(
            pipe(LogisticRegression(C=0.25, max_iter=2000, class_weight="balanced")),
            data,
            labels,
            cv=folds,
            method="predict_proba",
        )[:, 1]
        result[name] = metrics(labels, p, 0.5)
    return result


def ecg():
    from scripts import v166_ecg as e

    lock = v.read(OUT.parent / "v168/ecg_lock.json")
    model = v.verified(e.ROOT / "v166_ecg.joblib", lock["weights"])["model"]
    rows, manifest = cohort()
    waves = []
    for r, _ in rows:
        k = r["filename_lr"]
        files = [ROOT / (k + ext) for ext in (".hea", ".dat")]
        for path in files:
            v.require(v.sha(path) == manifest[k + path.suffix], "waveform")
        waves.append(e.pt.decode(*(path.read_bytes() for path in files)))
    x = np.stack(waves)
    y = np.array([int("NORM" not in labs) for _, labs in rows])
    z = np.load(ROOT / "replication.npz")
    np.testing.assert_array_equal(y, z["truth"])
    t = lock["threshold"]
    missed = (z["candidate"] < t) & (y == 1)
    result = dict(
        hash=lock["weights"],
        missed=int(missed.sum()),
        rejected_misses=int((missed & ~z["keep"]).sum()),
    )
    for label in ["MI", "STTC", "CD", "HYP"]:
        mask = np.array([label in labs for _, labs in rows])
        result[label] = dict(total=int(mask.sum()), missed=int((mask & missed).sum()))
    missing = x.copy()
    missing[:, 0] = 0
    for name, data in [
        ("clean", x),
        ("missing_first", missing),
        ("noise", x + np.random.default_rng(201).normal(0, 0.1, x.shape)),
        ("gain", x * 1.25),
    ]:
        p = model.predict_proba(e.summary(e.clean(data)))[:, 1]
        if name == "clean":
            np.testing.assert_allclose(p, z["candidate"], atol=1e-6)
        keep = np.array([e.accept(a) for a in data])
        result[name] = dict(
            metrics=metrics(y, p, t),
            retained=int(keep.sum()),
            rejected_positives=int(y[~keep].sum()),
        )
    return result


def risk(key, y, p, t):
    eps = 1e-6
    q = p.clip(eps, 1 - eps)
    cal = LogisticRegression(C=1e6).fit(np.log(q / (1 - q))[:, None], y)
    result = dict(
        slope=float(cal.coef_[0, 0]), intercept=float(cal.intercept_[0]), threshold=t
    )
    for margin in [0, 0.05, 0.1, 0.2]:
        keep = abs(p - t) >= margin
        result[str(margin)] = dict(
            retained=int(keep.sum()),
            errors=int((((p >= t) != y) & keep).sum()),
            rejected_positive=int(y[~keep].sum()),
        )
    return result


def main():
    start = time.monotonic()
    OUT.mkdir(exist_ok=True, parents=True)
    result = {}
    for i, key in [(10, "liver"), (1, "ckd")]:
        result[key] = tabular(i, key)
    result["ecg"] = ecg()
    for key in ["cnn", "gru", "surveycandidate", "replication"]:
        z = np.load(ROOT / (key + ".npz"))
        y = z["truth"]
        if key == "replication":
            p, t = z["candidate"], 0.34
            a = (z["original"] >= 0.5) == y
            b = (p >= t) == y
            result["ecg"]["mcnemar"] = binomtest(
                int((a & ~b).sum()), int((a != b).sum())
            ).pvalue
        else:
            p = z["scores"]
            t = (
                v.read(OUT.parent / "v170/prior_stroke.json")["panels"]["candidate"][
                    "all"
                ]["threshold"]
                if key == "surveycandidate"
                else v.read(ROOT / (key + ".json"))["threshold"]
            )
        result[key + "_risk"] = risk(key, y, p, t)
    result["seconds"] = time.monotonic() - start
    (OUT / "study.json").write_text(
        json.dumps(result, allow_nan=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    with threadpool_limits(1):
        main()
