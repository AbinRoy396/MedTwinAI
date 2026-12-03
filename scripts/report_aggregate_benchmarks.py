"""Reproduce aggregate benchmark checks without accessing patient-level data."""

import json
from math import sqrt
from pathlib import Path
from statistics import NormalDist

ROOT = Path(__file__).resolve().parents[1]


def wilson(successes: int, total: int) -> dict | None:
    if total == 0:
        return None
    z = NormalDist().inv_cdf(0.975)
    p = successes / total
    scale = 1 + z * z / total
    center = (p + z * z / (2 * total)) / scale
    radius = z * sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / scale
    return {"estimate": p, "ci_95": [max(0, center - radius), min(1, center + radius)]}


def summarize(record: dict) -> dict:
    (tn, fp), (fn, tp) = record["confusion_matrix"]
    return {
        "threshold": record["threshold"],
        "confusion_matrix": [[tn, fp], [fn, tp]],
        "sensitivity": wilson(tp, tp + fn),
        "specificity": wilson(tn, tn + fp),
        "false_negative_rate": wilson(fn, fn + tp),
        "roc_auc_reported": record.get("roc_auc", record.get("auc")),
        "brier_reported": record["brier"],
        "auprc": None,
        "calibration_intercept": None,
        "calibration_slope": None,
    }


def main() -> None:
    models = ROOT / "ai" / "models"
    heart = json.loads((models / "heart_disease_benchmark_metrics.json").read_text(encoding="utf-8"))
    public = json.loads((models / "public_disease_metrics.json").read_text(encoding="utf-8"))
    report = {"heart_cleveland": summarize(heart["cleveland"])}
    for site, result in heart["site_holdouts"].items():
        report[f"heart_{site}"] = {
            **summarize(result),
            "sex_subgroups_at_stored_thresholds": {
                group: summarize(values) for group, values in result["sex_subgroups"].items()
            },
        }
    report.update({name: summarize(entry["evaluation"]) for name, entry in public.items()})
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
