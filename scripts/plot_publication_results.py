"""Render a vector risk-coverage figure from recorded aggregate results."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path("research/results/tabular")
fig, ax = plt.subplots(figsize=(3.45, 2.32), layout="constrained")
for cohort, site, label in (
    ("heart", "hungarian", "Hungary"), ("heart", "switzerland", "Switzerland"),
    ("heart", "va", "VA"), ("diabetes", "holdout", "Diabetes"),
    ("ckd", "holdout", "CKD"), ("liver", "holdout", "Liver"),
):
    result = json.loads((root / f"{cohort}.json").read_text(encoding="utf-8"))
    summary = result["evaluations"][site]["selective"]
    x, y = zip(*summary["risk_coverage"])
    line, = ax.plot(x, y, label=label, linewidth=1)
    point = summary["clean_selective"]
    ax.scatter(point["coverage"], point["risk"], color=line.get_color(), s=12)
ax.set(xlim=(.4, 1.01), ylim=(-.012, .34), xlabel="Coverage", ylabel="Accepted error")
ax.tick_params(labelsize=8)
ax.grid(alpha=.22)
ax.legend(fontsize=7, ncol=2)
fig.savefig("paper/figures/risk_coverage.pdf")
