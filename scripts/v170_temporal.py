"""Offline paired comparisons, with hourly resampling by stay."""

import numpy as np
from scripts.v170_analysis import ROOT, OUT, b, summary, save, threadpool_limits
from scripts.v169_sepsis import burden


def groups(lengths):
    return np.repeat(np.arange(len(lengths)), lengths)


def run():
    gr = b.read(ROOT / "gru.json")
    a = np.load(ROOT / "gru.npz")
    r = np.load(ROOT / "27.npz")
    np.testing.assert_array_equal(a["truth"], r["truth"])
    b.require(b.sha(ROOT / "gru.pt") == gr["sha256"], "GRU weights")
    gr["validation"] = summary(
        a["val_truth"], a["val_scores"], gr["threshold"], groups(a["val_lengths"])
    )
    gr["test"] = summary(a["truth"], a["scores"], gr["threshold"], groups(a["lengths"]))
    idx = a["lengths"].cumsum()[:-1]
    t = b.read(ROOT / "baseline/fresh_evaluation_results.json")["27"]["metrics"][
        "threshold"
    ]
    for name, scores, cut in [
        ("original", r["scores"], t),
        ("gru", a["scores"], gr["threshold"]),
    ]:
        gr[name + "_burden"] = burden(
            np.split(a["truth"], idx), np.split(scores, idx), cut
        )
    save("gru", gr)
    panel = {}
    x = np.load(ROOT / "replication.npz")
    for key, t in [("original", 0.5), ("candidate", 0.34)]:
        panel["ecg_" + key] = summary(x["truth"], x[key], t)
        keep = x["keep"]
        panel["retained_" + key] = summary(x["truth"][keep], x[key][keep], t)
    for key, m in b.read(OUT / "prior_stroke.json")["panels"].items():
        x = np.load(ROOT / ("survey" + key + ".npz"))
        panel["survey_" + key] = summary(x["truth"], x["scores"], m["all"]["threshold"])
    save("replication_statistics", panel)


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
