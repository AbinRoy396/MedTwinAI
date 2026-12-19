"""Supplementary OOF intervals. Hold fitted fold rules fixed when bootstrapping."""

import numpy as np
from scripts.v170_analysis import ROOT, OUT, b, summary, save


def run():
    results = {}
    for task, info in b.read(OUT / "nested.json").items():
        z = np.load(ROOT / (task + "_nested.npz"))
        b.require(
            b.sha(ROOT / (task + "_nested.joblib")) == info["artifact_sha256"], "model"
        )
        y = z["truth"]
        panel = summary(y, z["calls"], 0.5)
        scores = summary(y, z["scores"], 0.5)
        for key in ["auroc", "auprc", "brier", "ece_10_bins"]:
            panel[key] = scores[key]
            panel["ci95"][key] = scores["ci95"][key]
        panel["calibration"] = scores["calibration"]
        panel["threshold"] = None
        panel["rule"] = "Outer fold calls at inner-development thresholds"
        for key in [
            "accuracy",
            "sensitivity",
            "specificity",
            "auroc",
            "auprc",
            "brier",
            "f1",
        ]:
            np.testing.assert_allclose(panel[key], info["nested"][key])
        results[task] = panel
    save("nested_statistics", results)


if __name__ == "__main__":
    run()
