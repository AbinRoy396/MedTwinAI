"""Offline CLI. Run from the repository root with python -m backend.app.evaluate_release."""

import argparse
from hashlib import sha256
import json
from pathlib import Path

from ai.model_artifacts import MODEL_ROOT

from .disease_risk_readiness import RELEASES, artifact_integrity, model_contract
from .model_evaluation import DatasetApproval, EvaluationError, evaluate_release, reliability_figure


PUBLIC_KEYS = {"diabetes": "diabetes", "chronic-kidney-disease": "ckd",
               "liver-disease": "liver_disease", "pneumonia": "pneumonia"}


def historical_reports():
    """Inventory existing aggregates without rerunning or attributing them to a new dataset."""
    root = Path(MODEL_ROOT)
    public_name = "public_disease_metrics.json"
    heart_name = "heart_disease_benchmark_metrics.json"
    source_bytes = {name: (root / name).read_bytes() for name in (public_name, heart_name)}
    public, heart = (json.loads(source_bytes[name]) for name in (public_name, heart_name))
    reports = []
    for model_id in RELEASES:
        contract = model_contract(model_id)
        digest, error = artifact_integrity(contract)
        report = {"model_id": model_id, "model_version": contract.version, "artifact_sha256": digest,
                  "artifact_status": error or "manifest_verified", "threshold": contract.threshold,
                  "evidence_category": "synthetic_demo", "new_labeled_evaluation": False,
                  "readiness_blockers": list(contract.unresolved), "aggregates": []}
        if model_id == "heart-disease":
            groups = [("cleveland_oof", heart["cleveland"], "retrospective_benchmark"),
                      *((site, metrics, "external_site_holdout") for site, metrics in heart["site_holdouts"].items())]
            name = heart_name
        elif model_id in PUBLIC_KEYS:
            key = PUBLIC_KEYS[model_id]
            results = public[key]
            groups = [(key, {**results["evaluation"], "sha256": results["dataset_version"]}, "retrospective_benchmark")]
            name = public_name
        else:
            reports.append(report)
            continue
        report.update(evidence_category="retrospective_benchmark", aggregate_source=name,
                      aggregate_source_sha256=sha256(source_bytes[name]).hexdigest())
        for dataset_id, metrics, category in groups:
            (tn, fp), (fn, tp) = metrics["confusion_matrix"]
            report["aggregates"].append({
                "dataset_id": dataset_id, "dataset_sha256": metrics.get("sha256"),
                "evidence_category": category, "n": tn + fp + fn + tp, "positive": fn + tp,
                "confusion_matrix": [[tn, fp], [fn, tp]], "roc_auc": metrics.get("roc_auc", metrics.get("auc")),
                "brier": metrics.get("brier"), "calibration_bins": metrics.get("calibration_bins", []),
                "ppv_from_counts": tp / (tp + fp) if tp + fp else None,
                "npv_from_counts": tn / (tn + fn) if tn + fn else None,
                "specificity_from_counts": tn / (tn + fp) if tn + fp else None,
                "sensitivity_from_counts": tp / (tp + fn) if tp + fn else None,
            })
        reports.append(report)
    return reports


def historical_reliability_figure(reports, path):
    """Plot the already published calibration bins without using prediction rows."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    figure = Figure(figsize=(10, 9), layout="constrained")
    FigureCanvasAgg(figure)
    axes = figure.subplots(3, 3, sharex=True, sharey=True).flatten()
    entries = [(report["model_id"], item) for report in reports for item in report["aggregates"]]
    for ax, (model, row) in zip(axes, entries):
        ax.plot([0, 1], [0, 1], "--", color="gray", linewidth=0.8)
        bins = row["calibration_bins"]
        ax.scatter([b["mean_probability"] for b in bins], [b["observed_fraction"] for b in bins],
                   s=[10 + 3 * b["n"] ** 0.5 for b in bins], color="#185f7d")
        ax.set(title=f"{model}: {row['dataset_id']} (n={row['n']})", xlim=(0, 1), ylim=(0, 1))
        ax.title.set_fontsize(9)
    for ax in axes[len(entries):]:
        ax.set_visible(False)
    figure.supxlabel("Mean predicted score in each populated bin")
    figure.supylabel("Observed positive fraction")
    figure.suptitle("Historical benchmark reliability (aggregate data, no new predictions)")
    with Path(path).open("xb") as stream:
        figure.savefig(stream, format="png", dpi=150)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--historical", action="store_true")
    parser.add_argument("--dataset", type=Path)
    parser.add_argument("--approval", type=Path)
    parser.add_argument("--reliability-png", type=Path)
    args = parser.parse_args()
    if args.historical:
        if args.dataset or args.approval:
            parser.error("--historical cannot be combined with dataset or approval options")
        report = historical_reports()
        if args.reliability_png:
            historical_reliability_figure(report, args.reliability_png)
    else:
        if not args.dataset or not args.approval:
            parser.error("--dataset and --approval are required")
        try:
            approval = DatasetApproval(**json.loads(args.approval.read_text(encoding="utf-8")))
        except (OSError, ValueError, TypeError):
            parser.error("invalid_approval_file")
        try:
            report = evaluate_release(args.dataset, approval)
            if args.reliability_png:
                reliability_figure(report, args.reliability_png)
        except EvaluationError as error:
            parser.exit(2, f"Evaluation blocked: {error}\n")
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
