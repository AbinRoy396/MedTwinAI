"""Development-only diagnostic experiments."""

from pathlib import Path
import json
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import (
    StratifiedKFold,
    cross_val_predict,
    StratifiedGroupKFold,
)
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from threadpoolctl import threadpool_limits
from scripts import v166_ecg as e
from scripts.v170_stats import summary
from scripts.v170_cnn import ROOT, cxr_parts
from scripts.v164 import sha

OUT = Path("ai/evaluation/v23")


def save(name, data):
    (OUT / (name + ".json")).write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n"
    )


def fit():
    return make_pipeline(
        SimpleImputer(add_indicator=True),
        StandardScaler(),
        LogisticRegression(C=0.1, max_iter=2000),
    )


def ecg():
    x, y, h, *_ = e.waves(False)
    assert h == e.OLD["ecg"]["development"]["hash"]
    rng = np.random.default_rng(230)
    noisy = x + rng.normal(0, 0.03, x.shape)
    drop = noisy.copy()
    drop[np.arange(len(x)), rng.integers(12, size=len(x))] = 0
    masked = x.copy()
    masked[:, 3] = 0
    f = lambda a: e.summary(e.clean(a))
    a, b, c, d = map(f, (x, noisy, drop, masked))
    results = {
        "development": h,
        "missing_lead_rejected": sum(int(not e.accept(z)) for z in masked),
    }
    for key, z in [("control", b), ("dropout", c)]:
        pred = np.empty((2, len(y)))
        for tr, te in StratifiedKFold(5, shuffle=True, random_state=230).split(a, y):
            m = fit().fit(np.vstack([a[tr], z[tr]]), np.tile(y[tr], 2))
            for j, data in enumerate((a, d)):
                pred[j, te] = m.predict_proba(data[te])[:, 1]
        results[key] = dict(
            clean=summary(y, pred[0], 0.34),
            masked=summary(y, pred[1], 0.34),
            flips=int(((pred[0] >= 0.34) != (pred[1] >= 0.34)).sum()),
        )
    save("ecg", results)


def image():
    from matplotlib.figure import Figure
    from sklearn.metrics import roc_curve, precision_recall_curve
    from sklearn.calibration import calibration_curve

    fig = Figure(figsize=(12, 4), layout="constrained")
    axes = fig.subplots(1, 3)
    fig.suptitle(
        "PneumoniaMNIST development split   /   Pixel ablations   /   Research only"
    )
    for ax, title, xlabel, ylabel in zip(
        axes,
        ["ROC", "Precision and recall", "Calibration"],
        ["False positive rate", "Recall", "Mean score"],
        ["Sensitivity", "Precision", "Observed fraction"],
    ):
        ax.set(
            title=title,
            xlabel=xlabel,
            ylabel=ylabel,
            xlim=(-0.02, 1.02),
            ylim=(-0.02, 1.02),
        )
        ax.grid(alpha=0.2)
    axes[2].plot([0, 1], [0, 1], "--", color="grey")
    path = ROOT.parent / "MedTwinAI-phase19/data/pneumoniamnist.npz"
    assert sha(path) == json.loads((ROOT / "cnn.json").read_text())["source"]
    parts, _ = cxr_parts(np.load(path))
    x, y = parts["train"]
    z, t = parts["val"]
    x = x.reshape(-1, 784)
    z = z.reshape(-1, 784)
    _, idx, n = np.unique(x, axis=0, return_index=True, return_counts=True)
    ids = idx[n == 1]
    rim = np.ones((28, 28), bool)
    rim[2:-2, 2:-2] = False
    result = {}
    for key, mask in [
        ("all", np.ones(784, bool)),
        ("rim", rim.ravel()),
        ("inside", ~rim.ravel()),
    ]:
        model = fit().fit(x[ids][:, mask], y[ids])
        p = model.predict_proba(z[:, mask])[:, 1]
        a, b, _ = roc_curve(t, p)
        axes[0].plot(a, b, label=key)
        a, b, _ = precision_recall_curve(t, p)
        axes[1].plot(b, a)
        a, b = calibration_curve(t, p, n_bins=8, strategy="quantile")
        axes[2].plot(b, a, "o-")
        result[key] = summary(t, p, 0.5)
    axes[0].legend()
    fig.savefig(OUT / "image.png", dpi=130)
    save("image", result)


def temporal():
    z = np.load(ROOT / "gru.npz")
    y = z["val_truth"].ravel()
    p = z["val_scores"].ravel()
    assert sum(z["val_lengths"]) == len(y) == len(p)
    res = {}
    for k in [1, 2, 3]:
        start = pos = hit = false = 0
        for length in z["val_lengths"]:
            end = start + int(length)
            a = p[start:end] >= 0.094
            b = y[start:end] == 1
            pos += int(b.any())
            run = 0
            detected = False
            last = -6
            for i, v in enumerate(a):
                run = run + 1 if v else 0
                if run >= k and i - last >= 6:
                    last = i
                    detected |= bool(b[i])
                    false += int(not b[i])
            hit += int(detected)
            start = end
        res[k] = dict(
            positive=pos,
            hit=hit,
            missed=pos - hit,
            false=false,
            per_day=false * 24 / len(y),
        )
    save("temporal", res)


def tabular(key, x, y, g):
    res = {}
    folds = list(StratifiedGroupKFold(5, shuffle=True, random_state=230).split(x, y, g))
    for name, data in [("missing", x.isna().astype(float)), ("features", x)]:
        raw = np.zeros(len(y))
        cal = raw.copy()
        for a, b in folds:
            inner = list(
                StratifiedGroupKFold(3, shuffle=True, random_state=231).split(
                    data.iloc[a], y[a], g[a]
                )
            )
            oof = cross_val_predict(
                fit(), data.iloc[a], y[a], cv=inner, method="decision_function"
            )
            m = fit().fit(data.iloc[a], y[a])
            raw[b] = m.predict_proba(data.iloc[b])[:, 1]
            cal[b] = (
                LogisticRegression()
                .fit(oof[:, None], y[a])
                .predict_proba(m.decision_function(data.iloc[b])[:, None])[:, 1]
            )
        res[name] = summary(y, raw, 0.5, g)
        if name == "features":
            res["nested"] = summary(y, cal, 0.5, g)
            if key == "stroke":
                mask = x.iloc[:, 0].to_numpy() < 60
                res["under60"] = summary(y[mask], cal[mask], 0.5, g[mask])
    save(key, res)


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
