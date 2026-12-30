"""Cluster-resampled binary summaries for offline research, including tied scores."""

import numpy as np


def ratios(y, p, t, weights):
    positive = weights * y
    negative = weights * (1 - y)
    pcount, ncount = positive.sum(), negative.sum()
    if not pcount or not ncount:
        return None
    tp = positive[p >= t].sum()
    fp = negative[p >= t].sum()
    tn, fn = ncount - fp, pcount - tp
    # Collapse tied scores together, in descending order.
    _, ids = np.unique(-p, return_inverse=True)
    a = np.bincount(ids, weights=positive)
    b = np.bincount(ids, weights=negative)
    cum = a.cumsum()
    precision = np.divide(cum, np.maximum(1, cum + b.cumsum()))
    auc = np.dot(b, cum - 0.5 * a) / (pcount * ncount)
    bins = np.searchsorted(np.linspace(0, 1, 11)[1:-1], p, side="right")
    total = weights.sum()
    f1 = 2 * tp / (2 * tp + fp + fn)
    return dict(
        accuracy=(tp + tn) / total,
        sensitivity=tp / pcount,
        specificity=tn / ncount,
        balanced_accuracy=0.5 * (tp / pcount + tn / ncount),
        precision=tp / (tp + fp) if tp + fp else np.nan,
        f1=f1,
        macro_f1=0.5 * (f1 + 2 * tn / (2 * tn + fn + fp)),
        auroc=auc,
        auprc=np.dot(a, precision) / pcount,
        brier=np.dot(weights, (p - y) ** 2) / total,
        ece_10_bins=np.abs(np.bincount(bins, weights=weights * (p - y))).sum() / total,
    )


def summary(y, p, t, groups=None, draws=1000):
    y, p = np.asarray(y), np.asarray(p, float)
    if (
        not 0 <= t <= 1
        or y.ndim != 1
        or y.shape != p.shape
        or set(y) != {0, 1}
        or not ((p >= 0) & (p <= 1)).all()
    ):
        raise ValueError("invalid binary panel")
    y = y.astype(int)
    unit = "record" if groups is None else "cluster"
    _, g = np.unique(
        np.arange(len(y)) if groups is None else groups, return_inverse=True
    )
    if len(g) != len(y):
        raise ValueError("length mismatch")
    n = g.max() + 1
    rng = np.random.default_rng(170)
    m = ratios(y, p, t, np.ones(len(y)))
    samples = []
    for _ in range(draws):
        w = np.bincount(rng.integers(n, size=n), minlength=n)[g]
        trial = ratios(y, p, t, w)
        if trial:
            samples.append(list(trial.values()))
    ci = {}
    for key, col in zip(m, np.asarray(samples).T):
        finite = col[np.isfinite(col)]
        ci[key] = dict(
            valid=len(finite),
            interval=np.quantile(finite, [0.025, 0.975]).tolist()
            if len(finite)
            else None,
        )
        if not np.isfinite(m[key]):
            m[key] = None
    cm = np.bincount(2 * y + (p >= t), minlength=4).tolist()
    bins = np.searchsorted(np.linspace(0, 1, 11)[1:-1], p, side="right")
    m.update(
        threshold=float(t),
        unit=unit,
        units=int(n),
        n=len(y),
        prevalence=y.mean(),
        confusion_tn_fp_fn_tp=cm,
        fp=cm[1],
        fn=cm[2],
        ci95=ci,
        draws=draws,
        calibration=[
            dict(
                bin=int(j),
                n=int((bins == j).sum()),
                predicted=p[bins == j].mean(),
                observed=y[bins == j].mean(),
            )
            for j in np.unique(bins)
        ],
    )
    return m
