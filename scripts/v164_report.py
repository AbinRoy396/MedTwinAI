"""Generate the inventory and paired comparisons from aggregate evidence only."""

import csv
import json
from pathlib import Path

HERE = Path("ai/evaluation/v164")
BASE = HERE.parent / "v163_full_revalidation"


def load(path):
    return json.loads(path.read_text(encoding="utf8"))


def main():
    rows = load(BASE / "fresh_evaluation_results.json")
    stroke = load(HERE / "stroke.json")["subgroups"]["all"]
    ecg = load(HERE / "ecg.json")["experiments"]["clean"]
    recovery = load(HERE / "recovery.json")
    paired = {
        (r["parent"], site): {tag: results[tag] for tag in ("original", "candidate")}
        for r in recovery.values()
        for site, results in (r["independent"] or {}).items()
    }
    paired[21, "NHANES G"] = stroke
    paired[26, "PTB-XL additional fold 10"] = ecg
    fields = [
        "sample_count",
        "accuracy",
        "accuracy_ci95",
        "sensitivity",
        "sensitivity_ci95",
        "specificity",
        "specificity_ci95",
        "precision",
        "f1",
        "balanced_accuracy",
        "auroc",
        "auprc",
        "brier",
        "ece_10_bins",
        "confusion_tn_fp_fn_tp",
        "threshold",
    ]
    with (HERE / "comparisons.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["parent", "cohort", "version", *fields])
        for (i, site), results in paired.items():
            for tag, m in results.items():
                writer.writerow([i, site, tag, *[m[k] for k in fields]])
    table = [
        "# Original artifact inventory",
        "",
        "The v1.6.3 research decisions remain in force. Baseline accuracy excludes the leaked reconstructions and the exploratory release probe. New columns show paired v1.6.4 accuracy by cohort. The stroke candidate column uses its original cutoff. All candidates remain offline.",
        "",
        "| # | Original | SHA-256 | Status | Baseline | New cohort | Original | Candidate |",
        "|---|---|---|---|---:|---|---:|---:|",
    ]

    def pct(m):
        return f"{m['accuracy']:.2%}"

    for k, r in rows.items():
        i = int(k)
        base = pct(r["metrics"]) if "metrics" in r and i not in (6, 9, 19) else "—"
        new = [(site, pair) for (parent, site), pair in paired.items() if parent == i]

        def join(values):
            return " / ".join(values) or "—"

        table.append(
            "| "
            + " | ".join(
                [
                    k,
                    r["model_id"],
                    r["sha256"],
                    r["status"],
                    base,
                    join(site for site, _ in new),
                    join(pct(p["original"]) for _, p in new),
                    join(pct(p["candidate"]) for _, p in new),
                ]
            )
            + " |"
        )
    (HERE / "inventory.md").write_text("\n".join(table) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
