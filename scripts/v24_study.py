"""V2.4 CPU development only, separate from all application registries."""

from scripts.v23_study import (
    ROOT,
    sha,
    cxr_parts,
    fit,
    summary,
    e,
    StratifiedKFold,
    StratifiedGroupKFold,
    cross_val_predict,
    SimpleImputer,
    threadpool_limits,
)
import numpy as np
import json, io
from pathlib import Path
from scipy.signal import resample_poly
from scipy.stats import binomtest
from PIL import Image
from sklearn.linear_model import LogisticRegression

OUT = Path("ai/evaluation/v24")


def save(name, data):
    (OUT / (name + ".json")).write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n"
    )


def metrics(y, p, t, g=None, base=None):
    r = summary(y, p, t, g)
    if base is not None:
        right = (p >= t) == y
        old = (base >= t) == y
        w = int((right & ~old).sum())
        l = int((old & ~right).sum())
        r["paired"] = dict(
            gains=w, losses=l, p=binomtest(w, w + l).pvalue if w + l else 1.0
        )
    return r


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
    altered = x.copy()
    altered[np.ix_(rng.random(len(x)) < 0.5, rim)] = 0

    def edit(a, typ):
        im = Image.fromarray(np.rint(a.reshape(28, 28) * 255).astype("uint8"))
        if typ == "jpeg":
            f = io.BytesIO()
            im.save(f, "JPEG", quality=35)
            im = Image.open(f)
        else:
            im = im.resize((14, 14)).resize((28, 28))
        return np.asarray(im, dtype=np.float32).ravel() / 255

    trials = {
        "clean": z,
        "black": z.copy(),
        "shuffled": z.copy(),
        **{k: np.stack([edit(a, k) for a in z]) for k in ["jpeg", "resized"]},
    }
    trials["black"][:, rim] = 0
    trials["shuffled"][:, rim] = z[rng.permutation(len(z))][:, rim]

    def norm(a):
        return (a - a.mean(1, keepdims=True)) / np.maximum(
            0.01, a.std(1, keepdims=True)
        )

    results = {}
    refs = {}
    for key, train in [
        ("control", x),
        ("masked", altered),
        ("normalized", norm(x)),
        ("interior", x[:, ~rim]),
    ]:
        m = fit().fit(train, y)
        results[key] = {}
        for name, a in trials.items():
            data = (
                norm(a)
                if key == "normalized"
                else a[:, ~rim]
                if key == "interior"
                else a
            )
            p = m.predict_proba(data)[:, 1]
            results[key][name] = metrics(t, p, 0.5, base=refs.get(name))
            if key == "control":
                refs[name] = p
            if name == "clean":
                clean = p
            results[key][name]["flips"] = int(((p >= 0.5) != (clean >= 0.5)).sum())
    save("image", results)


def ecg():
    x, y, h, *_ = e.waves(False)
    assert h == e.OLD["ecg"]["development"]["hash"]
    rng = np.random.default_rng(230)
    noisy = x + rng.normal(0, 0.03, x.shape)
    drop = noisy.copy()
    leads = rng.integers(12, size=len(x))
    ids = np.flatnonzero(rng.random(len(x)) < 0.2)
    drop[ids, leads[ids]] = 0

    def f(a):
        return e.summary(e.clean(a))

    a = f(x)
    models = {}
    for key, d in [("control", noisy), ("moderate", drop)]:
        b = f(d)
        models[key] = [
            (te, fit().fit(np.vstack([a[tr], b[tr]]), np.tile(y[tr], 2)))
            for tr, te in StratifiedKFold(5, shuffle=True, random_state=230).split(a, y)
        ]

    def trials():
        yield "clean", x
        z = x.copy()
        z[:, 3] = 0
        yield "avr", z
        yield "noise", x + rng.normal(0, 0.06, x.shape)
        yield "drift", x + 0.25 * np.sin(np.arange(1000) * 2 * np.pi * 0.25 / 100)
        yield "clipped", np.clip(x, -0.5, 0.5)
        yield "resampled", resample_poly(resample_poly(x, 4, 5, axis=-1), 5, 4, axis=-1)

    res = {}
    for name, z in trials():
        b = f(z)
        keep = np.array([e.accept(row) for row in z])
        res[name] = {"coverage": float(keep.mean())}
        ref = None
        for key, pairs in models.items():
            p = np.zeros(len(y))
            for te, m in pairs:
                p[te] = m.predict_proba(b[te])[:, 1]
            res[name][key] = metrics(y, p, 0.34, base=ref)
            ref = p
        save("ecg", res)


def temporal():
    z = np.load(ROOT / "gru.npz")
    y = z["val_truth"].ravel()
    p = z["val_scores"].ravel()
    g = np.repeat(np.arange(len(z["val_lengths"])), z["val_lengths"].astype(int))
    assert len(g) == len(y) == len(p)
    result = {"hourly": summary(y, p, 0.094, g)}
    for k, cool in [(1, 6), (2, 6), (1, 1), (2, 1), (0, 6)]:
        start = false = 0
        delays = []
        for size in z["val_lengths"]:
            end = start + int(size)
            b = y[start:end] > 0
            scores = p[start:end]
            if not k:
                scores = (scores + np.r_[scores[0], scores[:-1]]) / 2
            run = 0
            last = -cool
            first = None
            for j, u in enumerate(scores):
                run = run + 1 if u >= 0.094 else 0
                if run >= max(k, 1) and j - last >= cool:
                    last = j
                    if not b[j]:
                        false += 1
                    elif first is None:
                        first = int(j - np.flatnonzero(b)[0])
            if b.any():
                delays.append(first)
            start = end
        if k == 1 and cool == 6:
            base = delays
        diff = [i - j for i, j in zip(delays, base) if i is not None and j is not None]
        result[f"{k}_{cool}"] = dict(
            missed=delays.count(None),
            false=false,
            false_per_day=false * 24 / len(y),
            paired=len(diff),
            later=sum(i > 0 for i in diff),
            median_change=float(np.median(diff)),
            max_change=max(diff),
        )
    save("temporal", result)


def tabular(key, x, y, g):
    out = {}
    variants = {"control": x, "median": x}
    if key == "stroke":
        variants["no_age"] = x.iloc[:, 1:]
        z = x.copy()
        for name in x.columns[1:]:
            z[name + "_age"] = x[name] * x.iloc[:, 0]
        variants["interactions"] = z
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
            if name == "median":
                model.steps[0] = ("median", SimpleImputer(strategy="median"))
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
                out[name][label] = summary(y[mask], p[mask], 0.5, g[mask])
    save(key, out)


def development():
    from scripts.v170_nested import v
    import pandas as pd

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
        ecg()
        development()
