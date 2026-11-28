"""Render reproducible, metric-driven reports for the public benchmark models."""

import json
from pathlib import Path
from typing import Any


REPORTS = Path(__file__).resolve().parents[1] / "docs" / "evaluation_reports"


def _number(value: Any) -> str:
    if value is None:
        return "Not available"
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def _interval(value: Any) -> str:
    return f"{_number(value[0])}–{_number(value[1])}" if value else "Not available"


def _metric_rows(metrics: dict[str, Any], *, heart: bool = False) -> str:
    auc = metrics.get("auc") if heart else metrics.get("roc_auc")
    uncertainty = metrics.get("uncertainty_95", {})
    lines = [
        "| Metric | Estimate | 95% uncertainty interval |",
        "| --- | ---: | ---: |",
        f"| ROC-AUC | {_number(auc)} | {_interval(metrics.get('auc_ci_95') if heart else uncertainty.get('roc_auc'))} |",
        f"| Precision | {_number(metrics.get('precision'))} | {_interval(uncertainty.get('precision'))} |",
        f"| Recall | {_number(metrics.get('recall'))} | {_interval(uncertainty.get('recall'))} |",
        f"| F1 | {_number(metrics.get('f1'))} | {_interval(uncertainty.get('f1'))} |",
        f"| Accuracy | {_number(metrics.get('accuracy'))} | Not bootstrapped |",
        f"| Brier score | {_number(metrics.get('brier'))} | {_interval(uncertainty.get('brier'))} |",
    ]
    return "\n".join(lines)


def _confusion_matrix(metrics: dict[str, Any]) -> str:
    matrix = metrics.get("confusion_matrix")
    if matrix is None:
        return "Not available."
    return (
        "| | Predicted 0 | Predicted 1 |\n| --- | ---: | ---: |\n"
        f"| Actual 0 | {matrix[0][0]} | {matrix[0][1]} |\n"
        f"| Actual 1 | {matrix[1][0]} | {matrix[1][1]} |"
    )


def _calibration(metrics: dict[str, Any]) -> str:
    bins = metrics.get("calibration_bins", [])
    if not bins:
        return "No populated bins."
    lines = [
        "| Probability bin | n | Mean predicted | Observed positive fraction |",
        "| --- | ---: | ---: | ---: |",
    ]
    lines.extend(
        f"| [{item['lower']:.1f}, {item['upper']:.1f}{']' if item['upper'] == 1 else ')'}"
        f" | {item['n']} | {_number(item['mean_probability'])} | {_number(item['observed_fraction'])} |"
        for item in bins
    )
    return "\n".join(lines)


def _error_patterns(items: list[dict[str, Any]]) -> str:
    if not items:
        return "No additional feature-stratified error analysis was defined for this benchmark."
    lines = ["| Feature | Group | n | False positives | False negatives |", "| --- | --- | ---: | ---: | ---: |"]
    lines.extend(
        f"| {item['feature']} | {item['group']} | {item['n']} | {item['false_positives']} | {item['false_negatives']} |"
        for item in items
    )
    return "\n".join(lines)


def write_public_reports(report: dict[str, Any]) -> None:
    names = {
        "diabetes": "Diabetes",
        "ckd": "Chronic kidney disease",
        "liver_disease": "Liver disease",
        "pneumonia": "Pneumonia",
    }
    for key, title in names.items():
        result = report[key]
        evaluation = result["evaluation"]
        split = result["split"]
        exclusions = result["exclusions"]
        threshold = result["threshold_selection"]
        text = f"""# {title} Evaluation Report

**Status:** unvalidated public-data research benchmark. Not for diagnosis, triage, or treatment decisions.

## Dataset and model

- Dataset source: {result['url']}
- Dataset version: SHA-256 `{result['dataset_version']}`
- Model version: `{result['model_version']}`
- Target: {result['target']}
- Model: logistic regression with training-fold preprocessing
- Features: {', '.join(result['feature_names'])}
- Independent validation: {result['independent_validation']}

## Exclusions and split

- Exclusions: {json.dumps(exclusions, sort_keys=True)}
- Split: {json.dumps(split, sort_keys=True)}
- Threshold selection: {threshold['method']}; selected threshold `{threshold['threshold']:.3f}`.
- Final evaluation rows were not used to select the threshold: `{str(threshold['final_evaluation_used_for_selection']).lower()}`.

## Final evaluation

Positive cases: {evaluation['positives']} of {evaluation['rows']}; operating threshold: `{evaluation['threshold']:.3f}`.

{_metric_rows(evaluation)}

### Confusion matrix

Rows are actual labels; columns are predicted labels.

{_confusion_matrix(evaluation)}

### Calibration

Brier score and fixed-width calibration bins are reported; bins are descriptive and not a calibration guarantee.

{_calibration(evaluation)}

## Simple baseline

Baseline: {result['baseline']['method']}, evaluated on the same final split.

{_metric_rows(result['baseline']['evaluation'])}

### Baseline confusion matrix

{_confusion_matrix(result['baseline']['evaluation'])}

## Error-pattern review

False-positive and false-negative counts are stratified by selected measurements; small groups are descriptive only.
Rows missing the selected grouping feature remain in overall metrics but are not assigned to a subgroup.

{_error_patterns(result['error_patterns'])}

## Limitations

This benchmark has no intended-use external validation. A dataset hash identifies the downloaded bytes but does not establish representativeness or clinical validity. Bootstrap intervals resample cases within the final evaluation set and do not capture retraining, site, or dataset-selection uncertainty.
"""
        if key == "ckd":
            text += """

## Kidney feature-leakage audit

The target (`class`) is excluded from all model inputs. The current feature set contains no patient identifier or explicit duplicate target field. However, the UCI cohort includes diagnostic measurements (including serum creatinine, albumin, blood counts, and urinalysis) and disease/comorbidity fields (`htn`, `dm`, `cad`, `pe`, `ane`). Their timing relative to the CKD label is not established by this benchmark. The unusually high within-cohort score therefore remains at high risk of target-adjacent or ascertainment leakage and is not evidence of clinical generalization. A prospective assessment-time feature audit and independent cohort are unavailable.
"""
        if key == "diabetes":
            text += """

## Diabetes error-pattern interpretation

Review the false-negative counts in glucose and BMI groups above. Pima labels reflect a historical cohort of adult women of Pima Indian heritage, and these bins do not establish clinical thresholds or generalization to other populations.
"""
        if key == "liver_disease":
            text += """

## Liver error-pattern interpretation

Review the false-positive and false-negative counts by bilirubin and albumin above. The highly imbalanced error burden should be interpreted in the context of this regional cohort and label definition; independent compatible data were not evaluated.
"""
        text += """

## Regeneration

From the repository root, install `backend/requirements-demo.txt` and run `python -m ai.train_public_diseases`. This downloads the versioned source data, rebuilds artifacts and metrics, and regenerates this report.
"""
        slug = f"{key}.md"
        (REPORTS / slug).write_text(text, encoding="utf-8")


def write_heart_report(report: dict[str, Any]) -> None:
    sites = report["site_holdouts"]
    site_rows = [
        "| Site | n | Positive | ROC-AUC (95% interval) | Precision | Recall | F1 | Brier | Threshold |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for name, result in [("Cleveland (five-fold OOF)", report["cleveland"]), *sites.items()]:
        site_rows.append(
            f"| {name} | {result['n']} | {result['positive']} | "
            f"{_number(result.get('auc'))} ({_interval(result.get('auc_ci_95'))}) | "
            f"{_number(result.get('precision'))} | {_number(result.get('recall'))} | "
            f"{_number(result.get('f1'))} | {_number(result.get('brier'))} | "
            f"{_number(result.get('threshold'))} |"
        )
    calibration_sections = "\n\n".join(
        f"### {name}\n\n{_calibration(result)}"
        for name, result in [("Cleveland", report["cleveland"]), *sites.items()]
    )
    confusion_sections = "\n\n".join(
        "**" + name + "**\n\n" + _confusion_matrix(result)
        for name, result in [("Cleveland", report["cleveland"]), *sites.items()]
    )
    baseline = report["baseline"]["cleveland_oof"]
    text = f"""# Heart Disease Evaluation Report

**Status:** unvalidated public-data research benchmark. It classifies the historical UCI angiographic disease label (`num > 0`); it is not a prospective risk or future-event model.

## Dataset, features, and split

- Dataset: UCI Heart Disease, Cleveland training cohort; fixed site holdouts use Hungary, Switzerland, and VA Long Beach.
- Dataset version: Cleveland SHA-256 `{report['cleveland']['sha256']}`.
- Model version: `{report['model_version']}`.
- Features: {', '.join(report['features'])}. Later assessment-time availability is not established for all sites.
- Feature timing audit: angiographic vessel count (`ca`) is not included in the seven fitted inputs because it is measured with the angiographic label; timing for the remaining historical fields is still not established.
- Exclusions: {json.dumps(report['exclusions'], sort_keys=True)}; individual site exact training-feature matches are excluded and reported in `ai/models/heart_disease_benchmark_metrics.json`.
- Split: {json.dumps(report['split'], sort_keys=True)}.
- Threshold selection: {report['threshold_selection']['method']}; selected threshold `{report['threshold_selection']['threshold']:.3f}`. Site holdouts were not used for threshold selection.
- Independent compatible data: the source supplies three held-out sites; they are not independent intended-use or prospective validation cohorts.

## Evaluation summary

{chr(10).join(site_rows)}

### Selected-threshold confusion matrices

{confusion_sections}

### Cleveland internal evaluation

{_metric_rows(report['cleveland'], heart=True)}

### Simple baseline

Baseline: {report['baseline']['method']}; Cleveland out-of-fold predictions on the same cohort.

{_metric_rows(baseline, heart=True)}

### Calibration bins

Bins are descriptive and do not establish reliable calibration across sites.

{calibration_sections}

## Limitations

The bootstrap intervals quantify fixed-prediction case-sampling variability only. They do not cover retraining, site selection, temporal shift, or intended-use uncertainty. The outcome is a historical diagnosis label, not a defined longitudinal prediction target. No clinical deployment claim is supported.

## Regeneration

From the repository root, install `backend/requirements-demo.txt` and run `python -m ai.train_heart_benchmark`. This regenerates the threshold-bearing artifact, metrics, and this report.
"""
    (REPORTS / "heart_disease.md").write_text(text, encoding="utf-8")
