"""Report from aggregate evidence only."""

from pathlib import Path
import json
import numpy as np
from matplotlib.figure import Figure
from matplotlib import rcParams

root = Path("ai/evaluation/v24")


def read(k):
    return json.loads((root / (k + ".json")).read_text())


def run():
    rcParams.update(
        {
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.titlelocation": "left",
            "font.size": 10,
        }
    )
    fig = Figure(figsize=(13, 10), layout="constrained")
    fig.suptitle(
        "MedTwinAI   /   V2.4 development evidence   •   No external confirmation",
        fontsize=16,
    )
    axes = fig.subplots(3, 2).ravel()
    image, ecg, stroke = map(read, ["image", "ecg", "stroke"])
    colors = ["#18537d", "#008978", "#bc5a26", "#7455a5"]
    for ax, data, keys, metric, title in [
        (
            axes[0],
            image,
            ["clean", "black", "shuffled", "jpeg", "resized"],
            "specificity",
            "A   Imaging specificity by stress",
        ),
        (
            axes[1],
            {
                arm: {k: r[arm] for k, r in ecg.items()}
                for arm in ["control", "moderate"]
            },
            list(ecg),
            "specificity",
            "B   ECG specificity before abstention",
        ),
        (
            axes[2],
            stroke,
            ["under60", "older"],
            "auroc",
            "C   Prior stroke discrimination by age",
        ),
    ]:
        for i, (name, rows) in enumerate(data.items()):
            x = np.arange(len(keys)) + (i - (len(data) - 1) / 2) * 0.11
            y = [rows[k][metric] for k in keys]
            limits = np.array([rows[k]["ci95"][metric]["interval"] for k in keys])
            ax.vlines(x, *limits.T, color=colors[i])
            ax.scatter(x, y, color=colors[i], label=name, s=24)
        ax.set(
            title=title,
            xticks=np.arange(len(keys)),
            xticklabels=keys,
            ylim=(-0.04, 1.07),
        )
        ax.legend(
            ncol=2, fontsize=8, loc="lower center" if ax != axes[1] else "upper center"
        )
    ax = axes[3]
    ax.plot([0, 1], [0, 1], "--", color="grey")
    for i, (name, rows) in enumerate(image.items()):
        c = rows["clean"]["calibration"]
        ax.plot(
            [d["predicted"] for d in c],
            [d["observed"] for d in c],
            "o-",
            ms=3,
            label=name,
            color=colors[i],
        )
    ax.set(title="D   Clean image calibration", xlabel="Predicted", ylabel="Observed")
    ax.legend(fontsize=8)
    for ax, key in zip(axes[4:], ["control", "masked"]):
        cm = np.array(image[key]["black"]["confusion_tn_fp_fn_tp"]).reshape(2, 2)
        ax.imshow(cm, cmap="Blues", vmin=0, vmax=300)
        for (i, j), n in np.ndenumerate(cm):
            ax.text(
                j,
                i,
                str(n),
                ha="center",
                va="center",
                color="white" if n > 150 else "#152f42",
                fontsize=15,
            )
        ax.set(
            title="Black border   /   " + key,
            xticks=[0, 1],
            yticks=[0, 1],
            xlabel="Predicted class",
            ylabel="Reference class",
        )
    fig.savefig(root / "comparisons.png", dpi=175)


if __name__ == "__main__":
    run()
