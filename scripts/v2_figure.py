"""Vector panels from aggregate development and exposed evidence."""

import json
from pathlib import Path
import matplotlib.pyplot as plt

ROOT = Path("ai/evaluation/v2")


def run():
    dev = json.loads((ROOT / "development.json").read_text())
    study = json.loads((ROOT / "study.json").read_text())
    plt.rcParams.update(
        {
            "svg.fonttype": "none",
            "svg.hashsalt": "v2",
            "font.size": 8,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }
    )
    fig, axes = plt.subplots(1, 3, figsize=(9, 3), layout="constrained")
    for ax, key in zip(axes, ["diabetes", "heart"]):
        ax.plot([0, 1], [0, 1], ":", color="gray")
        for variant, color in [("raw", "#1a5680"), ("calibrated", "#a24211")]:
            m = dev[key]["scores"][variant]
            bins = m["calibration"]
            ax.plot(
                [b["predicted"] for b in bins],
                [b["observed"] for b in bins],
                "o-",
                ms=3,
                label=f"{variant}   Brier {m['brier']:.3f}",
                color=color,
            )
        ax.set(
            title=key.title() + " (development)",
            xlabel="Mean predicted probability",
            ylabel="Observed fraction",
            xlim=(-0.02, 1.02),
            ylim=(-0.02, 1.02),
        )
    ax = axes[2]
    for k, name, mark in [
        ("replication", "ECG", "o"),
        ("surveycandidate", "Prior stroke", "s"),
        ("gru", "Hourly sepsis", "^"),
        ("cnn", "Pneumonia", "x"),
    ]:
        points = study[k + "_risk"]
        n = points["0"]["retained"]
        pairs = [
            (v["retained"] / n, v["errors"] / v["retained"])
            for v in points.values()
            if isinstance(v, dict) and v["retained"]
        ]
        ax.plot(*zip(*pairs), marker=mark, ms=4, label=name)
    ax.set(
        title="Exposed panels",
        xlabel="Fraction retained",
        ylabel="Error among retained",
        xlim=(0, 1.03),
        ylim=(0, 1.03),
    )
    for ax in axes:
        ax.grid(alpha=0.18)
        ax.legend(fontsize=7, frameon=False)
    svg = ROOT / "reliability.svg"
    fig.savefig(svg, metadata={"Date": None})
    svg.write_text("\n".join(s.rstrip() for s in svg.read_text().splitlines()) + "\n")


if __name__ == "__main__":
    run()
