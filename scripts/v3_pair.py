"""Post hoc development comparison. Never persist individual outputs."""

import json
from pathlib import Path
import numpy as np
from scripts.v25_metrics import metrics


def run():
    source = Path("D:/MedTwinAI-v25")
    expected = json.loads(Path("ai/evaluation/v25/architectures.json").read_text())
    y = np.load(source / "signals.npz")["y"]
    arms = []
    for key in ["plain", "residual"]:
        p = np.load(source / (key + ".npy"))
        check = metrics(y, p, 0.5)
        for field in ["accuracy", "brier", "auroc", "sensitivity", "specificity"]:
            if abs(check[field] - expected[key][field]) > 1e-10:
                raise ValueError("prediction alignment")
        arms.append(p)
    a, b = arms
    average = (a + b) / 2
    phi = (np.stack(arms) - 0.5) / 2
    np.testing.assert_allclose(0.5 + phi.sum(axis=0), average, atol=1e-12)
    result = metrics(y, average, 0.5, base=a)
    result.update(
        mean_absolute_shapley=abs(phi).mean(axis=1).tolist(),
        disagreements=int(((a >= 0.5) != (b >= 0.5)).sum()),
        independent=False,
        promoted=False,
    )
    Path("ai/evaluation/v3/ecg_pair.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    run()
