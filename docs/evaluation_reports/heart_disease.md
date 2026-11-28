# Heart Disease Evaluation Report

**Status:** unvalidated public-data research benchmark. It classifies the historical UCI angiographic disease label (`num > 0`); it is not a prospective risk or future-event model.

## Dataset, features, and split

- Dataset: UCI Heart Disease, Cleveland training cohort; fixed site holdouts use Hungary, Switzerland, and VA Long Beach.
- Dataset version: Cleveland SHA-256 `a74b7efa387bc9d108d7d0115d831fe9b414b29ae7124f331b622b4efa0427c8`.
- Model version: `3.0`.
- Features: age, sex, cp, trestbps, chol, fbs, restecg. Later assessment-time availability is not established for all sites.
- Feature timing audit: angiographic vessel count (`ca`) is not included in the seven fitted inputs because it is measured with the angiographic label; timing for the remaining historical fields is still not established.
- Exclusions: {"conflicting_feature_groups": 0, "exact_duplicate_feature_rows": 0}; individual site exact training-feature matches are excluded and reported in `ai/models/heart_disease_benchmark_metrics.json`.
- Split: {"method": "five-fold stratified out-of-fold on Cleveland training cohort", "rows": 303, "seed": 42}.
- Threshold selection: maximize Youden J on Cleveland training-only out-of-fold probabilities; selected threshold `0.475`. Site holdouts were not used for threshold selection.
- Independent compatible data: the source supplies three held-out sites; they are not independent intended-use or prospective validation cohorts.

## Evaluation summary

| Site | n | Positive | ROC-AUC (95% interval) | Precision | Recall | F1 | Brier | Threshold |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Cleveland (five-fold OOF) | 303 | 139 | 0.841 (0.791–0.884) | 0.764 | 0.791 | 0.777 | 0.160 | 0.475 |
| hungarian | 293 | 105 | 0.835 (0.786–0.881) | 0.708 | 0.762 | 0.734 | 0.153 | 0.475 |
| switzerland | 123 | 115 | 0.764 (0.564–0.914) | 0.960 | 0.826 | 0.888 | 0.157 | 0.475 |
| va | 200 | 149 | 0.684 (0.598–0.763) | 0.806 | 0.839 | 0.822 | 0.186 | 0.475 |

### Selected-threshold confusion matrices

**Cleveland**

| | Predicted 0 | Predicted 1 |
| --- | ---: | ---: |
| Actual 0 | 130 | 34 |
| Actual 1 | 29 | 110 |

**hungarian**

| | Predicted 0 | Predicted 1 |
| --- | ---: | ---: |
| Actual 0 | 155 | 33 |
| Actual 1 | 25 | 80 |

**switzerland**

| | Predicted 0 | Predicted 1 |
| --- | ---: | ---: |
| Actual 0 | 4 | 4 |
| Actual 1 | 20 | 95 |

**va**

| | Predicted 0 | Predicted 1 |
| --- | ---: | ---: |
| Actual 0 | 21 | 30 |
| Actual 1 | 24 | 125 |

### Cleveland internal evaluation

| Metric | Estimate | 95% uncertainty interval |
| --- | ---: | ---: |
| ROC-AUC | 0.841 | 0.791–0.884 |
| Precision | 0.764 | 0.709–0.823 |
| Recall | 0.791 | 0.727–0.856 |
| F1 | 0.777 | 0.727–0.825 |
| Accuracy | 0.792 | Not bootstrapped |
| Brier score | 0.160 | 0.138–0.185 |

### Simple baseline

Baseline: DummyClassifier(strategy='prior'); Cleveland out-of-fold predictions on the same cohort.

| Metric | Estimate | 95% uncertainty interval |
| --- | ---: | ---: |
| ROC-AUC | 0.495 | 0.440–0.554 |
| Precision | 0.000 | 0.000–0.000 |
| Recall | 0.000 | 0.000–0.000 |
| F1 | 0.000 | 0.000–0.000 |
| Accuracy | 0.541 | Not bootstrapped |
| Brier score | 0.248 | 0.248–0.248 |

### Calibration bins

Bins are descriptive and do not establish reliable calibration across sites.

### Cleveland

| Probability bin | n | Mean predicted | Observed positive fraction |
| --- | ---: | ---: | ---: |
| [0.0, 0.2) | 82 | 0.100 | 0.098 |
| [0.2, 0.4) | 64 | 0.294 | 0.266 |
| [0.4, 0.6) | 40 | 0.509 | 0.525 |
| [0.6, 0.8) | 54 | 0.700 | 0.722 |
| [0.8, 1.0] | 63 | 0.861 | 0.857 |

### hungarian

| Probability bin | n | Mean predicted | Observed positive fraction |
| --- | ---: | ---: | ---: |
| [0.0, 0.2) | 121 | 0.099 | 0.099 |
| [0.2, 0.4) | 54 | 0.283 | 0.185 |
| [0.4, 0.6) | 25 | 0.524 | 0.680 |
| [0.6, 0.8) | 54 | 0.725 | 0.630 |
| [0.8, 1.0] | 39 | 0.875 | 0.821 |

### switzerland

| Probability bin | n | Mean predicted | Observed positive fraction |
| --- | ---: | ---: | ---: |
| [0.0, 0.2) | 9 | 0.124 | 0.778 |
| [0.2, 0.4) | 11 | 0.287 | 0.909 |
| [0.4, 0.6) | 15 | 0.516 | 0.800 |
| [0.6, 0.8) | 43 | 0.725 | 0.977 |
| [0.8, 1.0] | 45 | 0.878 | 0.978 |

### va

| Probability bin | n | Mean predicted | Observed positive fraction |
| --- | ---: | ---: | ---: |
| [0.0, 0.2) | 8 | 0.142 | 0.125 |
| [0.2, 0.4) | 24 | 0.337 | 0.583 |
| [0.4, 0.6) | 36 | 0.499 | 0.694 |
| [0.6, 0.8) | 33 | 0.722 | 0.758 |
| [0.8, 1.0] | 99 | 0.899 | 0.848 |

## Limitations

The bootstrap intervals quantify fixed-prediction case-sampling variability only. They do not cover retraining, site selection, temporal shift, or intended-use uncertainty. The outcome is a historical diagnosis label, not a defined longitudinal prediction target. No clinical deployment claim is supported.

## Regeneration

From the repository root, install `backend/requirements-demo.txt` and run `python -m ai.train_heart_benchmark`. This regenerates the threshold-bearing artifact, metrics, and this report.
