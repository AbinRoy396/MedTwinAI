from scipy.stats import binomtest
from scripts.v170_stats import summary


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
