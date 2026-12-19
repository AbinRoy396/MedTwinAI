"""Rebuild the manuscript tables from public aggregates and figure from local scores."""

from pathlib import Path
import json
from scripts.v167_policy import assess

OUT = Path("ai/evaluation/v170")


def read(key):
    return json.loads((OUT / (key + ".json")).read_text())


def metrics(m):
    if not m:
        return "unavailable"
    keys = ["accuracy", "sensitivity", "specificity", "auroc", "auprc"]
    return " / ".join(f"{m[k]:.3f}" for k in keys) + f" ({m['fp']} FP, {m['fn']} FN)"


def tables():
    old = read("../v169/decisions")
    replay = read("replay")
    stats = read("statistics")
    new = read("replication_statistics")
    header = "Values show accuracy / sensitivity / specificity / AUROC / average precision. N counts observations. A question mark means subject count unknown. See [methods](V170_MASTER_PROGRESS.md) for uncertainty and limitations.\n"
    lines = [
        "# Table A. Original artifacts",
        header,
        "ID | Model | SHA-256 | Replay source | N / subjects | Results | Recorded separation on prior benchmark | Decision and reason | Required recovery",
        "---|---|---|---|---|---|---|---|---",
    ]
    for k, r in old.items():
        x = replay[k]
        if not x["loaded"] or x["sha256"] != r["sha256"]:
            raise ValueError(k)
        panels = r["panels"]
        keys = [a for a in stats if a.split("_")[0] == k]
        dataset = panels[0]["dataset"] if panels else "None eligible"
        n = (
            " / ".join(
                [str(panels[0]["sample_count"]), str(panels[0]["subjects"] or "?")]
            )
            if panels
            else "0 / ?"
        )
        if k in ("9", "19"):
            n = "123 / ? and 198 / ?"
            dataset = "UCI45 Switzerland and VA"
        if k in ("21", "28", "26"):
            a = new["ecg_original" if k == "26" else "survey_" + k]
            dataset += " and " + (
                "PTB-XL replication" if k == "26" else "NHANES 2003-04"
            )
            n += f" and {a['n']} / {400 if k == '26' else '4353 respondent keys'}"
        else:
            a = None
        results = [
            (key.split("_", 1)[1] + " " if "_" in key else "") + metrics(stats[key])
            for key in keys
        ]
        if a:
            results.append("Replication " + metrics(a))
        reason = (
            r["missing"]
            or ", ".join(sorted({f for fs in r["failures"].values() for f in fs}))
            or "patient independence unresolved"
        )
        lines.append(
            " | ".join(
                [
                    k,
                    r["model"],
                    r["sha256"],
                    dataset,
                    n,
                    "<br>".join(results) or "No eligible endpoint",
                    str(r["verified"]),
                    r["status"] + " -- " + reason,
                    r["next"],
                ]
            )
        )
    Path("docs/V170_ORIGINALS.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    lines = [
        "# Table B. Challengers evaluated this cycle",
        header,
        "Deltas are candidate minus original on identical rows. Within-source estimates cannot confer external acceptance. Intervals cover accuracy only here. Full results are in the aggregate JSON files.\n",
        "Parent | Method and development source | SHA-256 | Development | Comparison panel | Results | Accuracy 95% interval | Change in accuracy, FP, FN | Decision",
        "---|---|---|---|---|---|---|---|---",
    ]

    def add(k, name, h, dev, scope, m, base=None):
        failures = assess(int(k), m)
        reason = (
            "FAIL " + ", ".join(failures)
            if failures
            else "BLOCKED pending independent confirmation"
        )
        interval = (
            m["ci95"]["accuracy"]["interval"] if "ci95" in m else m["accuracy_ci95"]
        )
        delta = (
            f"{m['accuracy'] - base['accuracy']:+.4f}, {m['fp'] - base['fp']:+d}, {m['fn'] - base['fn']:+d}"
            if base
            else "unpaired"
        )
        lines.append(
            " | ".join(
                [
                    k,
                    name,
                    h,
                    dev,
                    scope,
                    metrics(m),
                    str([round(a, 4) for a in interval]),
                    delta,
                    reason,
                ]
            )
        )

    for key, r in read("nested").items():
        add(
            str(r["parent"]),
            key
            + " "
            + r["final"]
            + (" Cleveland" if key == "heart" else " source as A"),
            r["artifact_sha256"],
            metrics(r["nested"]),
            "Nested OOF only",
            r["nested"],
        )
    for key in ["cnn", "gru"]:
        r = read(key)
        k = str(r["parent"])
        add(
            k,
            key.upper() + " " + ("PneumoniaMNIST" if k == "25" else "PhysioNet 2019"),
            r["sha256"],
            metrics(r["validation"]),
            "Exposed test",
            r["test"],
            stats[k],
        )
    r = read("paired23")
    add(
        "23",
        "UCI529 cutoff 0.216",
        r["sha256"],
        "Frozen threshold only",
        "Exposed test",
        r["candidate"],
        stats["23"],
    )
    add(
        "26",
        "PTB-XL binary",
        read("ecg")["candidate"],
        metrics(read("../v168/ecg_lock")["development"]),
        "400 new subjects",
        new["ecg_candidate"],
        new["ecg_original"],
    )
    add(
        "21",
        "NHANES balanced",
        read("prior_stroke")["candidate_sha256"],
        metrics(read("../v168/stroke_selection")["development"]["balanced"]),
        "2003-04",
        new["survey_candidate"],
        new["survey_21"],
    )
    Path("docs/V170_CHALLENGERS.md").write_text(
        "\n".join(lines) + "\n", encoding="utf8"
    )


def plot():
    import numpy as np
    import matplotlib.pyplot as plt
    from scripts.v170_fetch import ROOT

    plt.rcParams.update(
        {
            "svg.fonttype": "none",
            "svg.hashsalt": "v170",
            "font.size": 8,
            "axes.spines.right": False,
            "axes.spines.top": False,
        }
    )
    fig, axes = plt.subplots(4, 4, figsize=(9, 9), layout="constrained")
    stats = read("statistics")
    new = read("replication_statistics")
    for row, (name, k, c) in enumerate(
        [
            ("ECG", "26", "candidate"),
            ("Prior stroke", "21", "surveycandidate"),
            ("Pneumonia", "25", "cnn"),
            ("Hourly sepsis", "27", "gru"),
        ]
    ):
        ax = axes[row]
        for j, col in enumerate(["#185583", "#ad4518"]):
            if k == "26":
                x = np.load(ROOT / "replication.npz")
                key = ["original", c][j]
                m = new["ecg_" + key]
                p = x[key]
            else:
                key = [("survey" if k == "21" else "") + k, c][j]
                x = np.load(ROOT / (key + ".npz"))
                p = x["scores"]
                m = (
                    new[["survey_21", "survey_candidate"][j]]
                    if k == "21"
                    else (stats[k] if not j else read(c)["test"])
                )
            y = x["truth"]
            pred = p[None, :] >= np.linspace(1, 0, 201)[:, None]
            tp = pred[:, y == 1].sum(1)
            recall = tp / (y == 1).sum()
            ax[0].plot(
                pred[:, y == 0].mean(1),
                recall,
                color=col,
                label=["Original", "Challenger"][j],
            )
            ax[1].plot(
                recall,
                np.divide(
                    tp, pred.sum(1), where=pred.sum(1) > 0, out=np.ones_like(recall)
                ),
                color=col,
            )
            ax[2].plot(
                *[[b[a] for b in m["calibration"]] for a in ["predicted", "observed"]],
                ".-",
                color=col,
            )
            tn, fp, fn, tp = m["confusion_tn_fp_fn_tp"]
            ax[3].text(
                0.5,
                0.78 - 0.50 * j,
                f"TN {tn:5}   FP {fp:5}\nFN {fn:5}   TP {tp:5}",
                ha="center",
                va="center",
                color=col,
                family="monospace",
            )
        ax[3].axis("off")
        ax[0].set_ylabel(name + "\nSensitivity")
        for i in range(3):
            ax[i].set(
                xlim=(-0.03, 1.03),
                ylim=(-0.03, 1.03),
                xlabel=["False positive rate", "Recall", "Mean score"][i],
            )
            ax[i].grid(alpha=0.18)
            if i != 1:
                ax[i].plot([0, 1], [0, 1], ":", color="gray", lw=0.8)
    for a, t in zip(
        axes[0], ["ROC", "Precision", "Observed fraction", "Confusion counts"]
    ):
        a.set_title(t)
    axes[0, 0].legend(loc="lower right", fontsize=7)
    fig.savefig(OUT / "comparison.svg", metadata={"Date": None})
    path = OUT / "comparison.svg"
    svg = path.read_text(encoding="utf8")
    path.write_text("\n".join(line.rstrip() for line in svg.splitlines()) + "\n", encoding="utf8")


if __name__ == "__main__":
    tables()
    plot()
