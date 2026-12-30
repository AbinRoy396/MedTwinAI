# V3.1 final report

## Executive summary

V3.1 evaluated two original classifiers on a later public survey, ran all 28 estimators on synthetic inputs, fitted grouped tree candidates and trained an augmented ECG network. Integrated gradients and CPU/GPU score checks used synthetic inputs for models 25 and 26. No replacement was accepted. No release or deployment was authorized.

Measure | V3.0 | V3.1
---|---|---
Original SHA-256 matches | 28 | 28
Technical PASS / FAIL / BLOCKED | 25 / 0 / 3 | 25 / 0 / 3
Numerical PASS / FAIL / BLOCKED | 6 / 14 / 8 | 6 / 14 / 8
Independent PASS / FAIL / BLOCKED | 0 / 14 / 14 | 0 / 14 / 14
Accepted replacements | 0 | 0
Local synthetic browser suite | 6 passed | 6 passed
Responsive widths | 6 | 9

The 14 retained failures include adverse benchmarks. They do not represent 14 new external studies. V3.0 execution evidence was distributed across historical probes. V3.1 verified repeated estimator calls in one audit.

## Performance and recovery

[All 28 models](V31_MODEL_RESULTS.md) · [14 failures and eight blockers](V31_FAILURE_RECOVERY_MATRIX.md) · [Technical fixes](V31_TECHNICAL_RECOVERY.md) · [Training](V31_TRAINING_REGISTER.md) · [Comparisons](V31_CANDIDATE_COMPARISONS.md) · [Statistical limits](V31_STATISTICAL_ANALYSIS.md)

The [later survey](V31_INDEPENDENT_VALIDATION.md) provided 6,053 eligible respondents. Model 28 missed all 66 reported positives among 3,287 respondents younger than 60 despite 98% accuracy. Model 21 raised 2,213 false alarms among 2,766 older respondents. Neither estimates future risk. These results support retaining both adverse decisions.

[Heart ranking improved](V31_TABULAR_RESEARCH.md) on development folds. [Border repair](V31_IMAGING_RESEARCH.md) preserved clean decisions, but induced ten misses under corruption. [ECG](V31_ECG_RESEARCH.md) retained substantial noise sensitivity. [Alert smoothing](V31_SEPSIS_STROKE.md) modestly reduced the false-alert rate. [Medication](V31_MEDICATION_RESEARCH.md) remains withheld.

## Engineering and quality

[11 reopened phases and 20 workstreams](V31_MASTER_EXECUTION_TRACKER.md) · [Digital twin](V31_DIGITAL_TWIN.md) · [Linkage](V31_MULTIMODAL_LINKAGE.md) · [Explanations](V31_EXPLAINABILITY.md) · [Before and after](V31_FRONTEND_AUDIT.md) · [Accessibility](V31_ACCESSIBILITY.md) · [Security](V31_SECURITY.md) · [Quality](V31_QUALITY_AUDIT.md) · [Reproduction](V31_REPRODUCIBILITY.md)

## Academic and portfolio readiness

[IEEE draft](../paper/v31/main.pdf) · [LaTeX](../paper/v31/main.tex) · [17 references](../paper/v31/references.bib) · [B.Tech DOCX](v31/report.docx) · [Report PDF](v31/report.pdf) · [20 editable slides](v31/defense.pptx) · [112 viva answers](v31/VIVA.md).

Suitable for a supervised project demonstration and research portfolio with limitations visible. Manuscript and report are anonymous working drafts pending author, institutional and statistical review. No submission. Clinical evaluation and deployment remain unauthorized.

## Evidence recovery

[Public sources](V31_DATASET_REGISTER.md) · [Private offline commands](V31_DATASET_RECOVERY.md) · [Remaining dependencies](V31_REMAINING_BLOCKERS.md) · [PR and CI](https://github.com/AbinRoy396/MedTwinAI/pull/8)

Implementation commits include d5cdbe3, 549c07d, b74b574, 3b3ead9, f43ab3c, 3505ba7, 2911baf, 81ffeb3 and d44e120.
