"""Aggregate figures for development only. Read local scores, never publish them."""

import json
import numpy as np
from matplotlib.figure import Figure
from sklearn.metrics import roc_curve, precision_recall_curve
from scripts.v25_ecg import cache
from pathlib import Path

out = Path("ai/evaluation/v25")
data = np.load(cache / "signals.npz")
y = data["y"]
fig = Figure(figsize=(12, 8), layout="constrained")
fig.suptitle(
    "MedTwinAI   /   PTB-XL development   •   1,447 out-of-fold observations",
    fontsize=16,
)
axes = fig.subplots(2, 3).ravel()
results = json.loads((out / "architectures.json").read_text())
for i, (name, r) in enumerate(results.items()):
    p = np.load(cache / (name + ".npy"))
    c = ["#075985", "#b45309"][i]
    a, b, _ = roc_curve(y, p)
    axes[0].plot(a, b, label=name, color=c)
    a, b, _ = precision_recall_curve(y, p)
    axes[1].plot(b, a, color=c)
    bins = r["calibration"]
    axes[2].plot(
        [k["predicted"] for k in bins], [k["observed"] for k in bins], "o-", color=c
    )
    v = [r[key] for key in ("0", "0.1", "0.2")]
    axes[3].plot([u["coverage"] for u in v], [u["risk"] for u in v], "o-", color=c)
    m = np.asarray(r["confusion_tn_fp_fn_tp"]).reshape(2, 2)
    ax = axes[i + 4]
    ax.imshow(m, cmap="Blues", vmin=0, vmax=700)
    ax.set(
        title=name.title() + "   /   threshold 0.50",
        xlabel="Predicted",
        ylabel="Reference",
        xticks=[0, 1],
        yticks=[0, 1],
    )
    for (a, b), n in np.ndenumerate(m):
        ax.text(
            b,
            a,
            str(n),
            ha="center",
            va="center",
            fontsize=16,
            color="white" if n > 350 else "black",
        )
axes[0].legend()
axes[2].plot([0, 1], [0, 1], ":", color="gray")
axes[1].axhline(y.mean(), ls=":", color="gray")
for ax, (name, xlabel, ylabel) in zip(
    axes,
    [
        ("ROC", "False positive rate", "Sensitivity"),
        ("Precision and recall", "Recall", "Precision"),
        ("Calibration", "Predicted", "Observed"),
        ("After signal quality checks", "Coverage", "Error fraction"),
    ],
):
    ax.set(title=name, xlabel=xlabel, ylabel=ylabel)
    ax.grid(alpha=0.15)
fig.savefig(out / "ecg.png", dpi=180)
