"""V2.5 CPU development only, separate from all application registries."""

import json
from pathlib import Path

import numpy as np
from scripts.v25_metrics import metrics
from sklearn.linear_model import LogisticRegression

from scripts.v23_study import (
    ROOT,
    StratifiedGroupKFold,
    cross_val_predict,
    cxr_parts,
    fit,
    sha,
    summary,
    threadpool_limits,
)

OUT = Path("ai/evaluation/v25")


def save(name, data):
    (OUT / (name + ".json")).write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n"
    )


def image():
    path = ROOT.parent / "MedTwinAI-phase19/data/pneumoniamnist.npz"
    assert sha(path) == json.loads((ROOT / "cnn.json").read_text())["source"]
    parts, _ = cxr_parts(np.load(path))
    x, y = parts["train"]
    z, t = parts["val"]
    x = x.reshape(-1, 784)
    z = z.reshape(-1, 784)
    _, idx, n = np.unique(x, axis=0, return_index=True, return_counts=True)
    ids = idx[n == 1]
    x, y = x[ids], y[ids]
    rim = np.ones((28, 28), bool)
    rim[2:-2, 2:-2] = False
    rim = rim.ravel()
    rng = np.random.default_rng(240)

    rng.random(len(x))
    trials = {"clean": z, "black": z.copy(), "shuffled": z.copy()}
    trials["black"][:, rim] = 0
    trials["shuffled"][:, rim] = z[rng.permutation(len(z))][:, rim]
    perm = x.copy()
    perm[:, rim] = x[rng.permutation(len(x))][:, rim]
    ref = {}
    result = {}
    for key, a, b in [
        ("control", x, y),
        ("exchange", np.vstack([x, perm]), np.tile(y, 2)),
    ]:
        model = fit().fit(a, b)
        result[key] = {}
        for test, values in trials.items():
            p = model.predict_proba(values)[:, 1]
            result[key][test] = metrics(t, p, 0.5, base=ref.get(test))
            ref[test] = p
    save("image", result)


def temporal():
    z = np.load(ROOT / "gru.npz")
    p, y = z["val_scores"].ravel(), z["val_truth"].ravel()
    start = 0
    records = []
    for size in z["val_lengths"]:
        end = start + int(size)
        scores, truth = p[start:end], y[start:end]
        row = [size, truth.any()]
        for k in [1, 2]:
            last = -6
            run = false = 0
            first = -1
            for j, u in enumerate(scores):
                run = run + 1 if u >= 0.094 else 0
                if run >= k and j - last >= 6:
                    last = j
                    if not truth[j]:
                        false += 1
                    elif first < 0:
                        first = j
            row.extend([false, first])
        records.append(row)
        start = end
    assert start == len(y) == len(p)

    def estimates(a):
        h, pos, f1, t1, f2, t2 = a.T
        both = (t1 >= 0) & (t2 >= 0)
        if not both.any():
            return None
        return [
            (f2 - f1).sum() * 24 / h.sum(),
            ((t2 >= 0).sum() - (t1 >= 0).sum()) / pos.sum(),
            np.mean(t2[both] > t1[both]),
        ]

    a = np.array(records)
    rng = np.random.default_rng(250)
    boot = [estimates(a[rng.integers(len(a), size=len(a))]) for _ in range(5000)]
    save(
        "timing",
        dict(
            stays=len(a),
            estimate=estimates(a),
            ci=np.percentile(
                [b for b in boot if b is not None], [2.5, 97.5], axis=0
            ).tolist(),
        ),
    )


def tabular(key, x, y, g):
    out = {}
    excluded = {
        "ckd": ["al", "sc", "bu", "sg"],
        "heart": ["ca", "thal", "oldpeak"],
        "liver": ["total_bilirubin", "direct_bilirubin", "sgpt", "sgot"],
        "diabetes": ["glucose", "insulin"],
    }
    variants = {"control": x}
    if key == "stroke":
        variants["balanced"] = x
    else:
        variants["ablate"] = x.drop(columns=excluded[key])
    for name, data in variants.items():
        p = np.empty(len(y))
        for a, b in StratifiedGroupKFold(5, shuffle=True, random_state=230).split(
            data, y, g
        ):
            inner = list(
                StratifiedGroupKFold(3, shuffle=True, random_state=231).split(
                    data.iloc[a], y[a], g[a]
                )
            )
            model = fit()
            if name == "balanced":
                model.set_params(logisticregression__class_weight="balanced")
            oof = cross_val_predict(
                model, data.iloc[a], y[a], cv=inner, method="decision_function"
            )
            model.fit(data.iloc[a], y[a])
            p[b] = (
                LogisticRegression()
                .fit(oof[:, None], y[a])
                .predict_proba(model.decision_function(data.iloc[b])[:, None])[:, 1]
            )
        if name == "control":
            ref = p
        out[name] = metrics(y, p, 0.5, g, ref)
        if key == "stroke":
            for label, mask in [
                ("under60", x.iloc[:, 0].to_numpy() < 60),
                ("older", x.iloc[:, 0].to_numpy() >= 60),
            ]:
                out[name][label] = {
                    str(t): summary(y[mask], p[mask], t, g[mask])
                    for t in [0.03, 0.05, 0.1, 0.5]
                }
    save(key, out)


def development():
    import pandas as pd

    from scripts.v170_nested import v

    def record(k, x, y, source, g=None):
        if g is None:
            g = pd.util.hash_pandas_object(x, index=False).to_numpy()
        tabular(k, x, y, g)

    for i, k in [(10, "liver"), (1, "ckd"), (4, "diabetes")]:
        _, s, c, a, b = v.public(i)
        if i != 4:
            f, cols, _, g = v.load_task(k, v.D)
            _, _, test = v.split_task(k, f, cols, g)
            a = a[
                ~pd.util.hash_pandas_object(a[c], index=False).isin(
                    v.keys(f.iloc[test][c])
                )
            ]
        v.require(
            not v.keys(a[c]) & v.keys(b[c])
            and s["sha256"] == v.ROWS[str(i)]["dataset_sha256"],
            "source",
        )
        record(k, a[c], a.target.to_numpy(), s["sha256"])
    src = v.RAW / "tabular/heart_disease.csv"
    v.require(v.sha(src) == v.ROWS["19"]["dataset_sha256"], "source")
    f = pd.read_csv(src, na_values="?")
    record(
        "heart", f.iloc[:, :-1].astype(float), (f.target > 0).to_numpy(int), v.sha(src)
    )
    old = v.read("ai/v15/stroke.json")
    train = [
        r
        for r in v.training_stroke(v.BASE / "MedTwinAI-v15", v.Counter())
        if v.group(r[0]) == "train"
    ]
    record(
        "stroke",
        pd.DataFrame([r[1] for r in train], columns=old["features"], dtype=float),
        np.array([r[2] for r in train]),
        old["source_hash"],
        np.array([r[0] for r in train]),
    )


if __name__ == "__main__":
    with threadpool_limits(1):
        temporal()
        image()

        development()
