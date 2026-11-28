# Chronic kidney disease Evaluation Report

**Status:** unvalidated public-data research benchmark. Not for diagnosis, triage, or treatment decisions.

## Dataset and model

- Dataset source: https://archive.ics.uci.edu/static/public/336/data.csv
- Dataset version: SHA-256 `0eeea8d17f5ad8792d854999d6ddf1602ec4e116616f6ccdfdaef0ba8109e694`
- Model version: `3.0`
- Target: UCI class=ckd
- Model: logistic regression with training-fold preprocessing
- Features: age, bp, sg, al, su, rbc, pc, pcc, ba, bgr, bu, sc, sod, pot, hemo, pcv, wc, rc, htn, dm, cad, appet, pe, ane
- Independent validation: No compatible independent dataset evaluated.

## Exclusions and split

- Exclusions: {"conflicting_feature_groups": 0, "duplicate_rows": 0, "total_excluded": 0}
- Split: {"evaluation_rows": 100, "method": "stratified random holdout", "seed": 42, "test_fraction": 0.25, "training_rows": 300}
- Threshold selection: maximize Youden J on five-fold training-only out-of-fold probabilities; selected threshold `0.470`.
- Final evaluation rows were not used to select the threshold: `false`.

## Final evaluation

Positive cases: 62 of 100; operating threshold: `0.470`.

| Metric | Estimate | 95% uncertainty interval |
| --- | ---: | ---: |
| ROC-AUC | 1.000 | 1.000–1.000 |
| Precision | 1.000 | 1.000–1.000 |
| Recall | 0.984 | 0.952–1.000 |
| F1 | 0.992 | 0.975–1.000 |
| Accuracy | 0.990 | Not bootstrapped |
| Brier score | 0.009 | 0.002–0.018 |

### Confusion matrix

Rows are actual labels; columns are predicted labels.

| | Predicted 0 | Predicted 1 |
| --- | ---: | ---: |
| Actual 0 | 38 | 0 |
| Actual 1 | 1 | 61 |

### Calibration

Brier score and fixed-width calibration bins are reported; bins are descriptive and not a calibration guarantee.

| Probability bin | n | Mean predicted | Observed positive fraction |
| --- | ---: | ---: | ---: |
| [0.0, 0.2) | 37 | 0.026 | 0.000 |
| [0.2, 0.4) | 1 | 0.290 | 0.000 |
| [0.4, 0.6) | 2 | 0.461 | 1.000 |
| [0.6, 0.8) | 1 | 0.778 | 1.000 |
| [0.8, 1.0] | 59 | 0.983 | 1.000 |

## Simple baseline

Baseline: DummyClassifier(strategy='prior'), evaluated on the same final split.

| Metric | Estimate | 95% uncertainty interval |
| --- | ---: | ---: |
| ROC-AUC | 0.500 | 0.500–0.500 |
| Precision | 0.620 | 0.620–0.620 |
| Recall | 1.000 | 1.000–1.000 |
| F1 | 0.765 | 0.765–0.765 |
| Accuracy | 0.620 | Not bootstrapped |
| Brier score | 0.236 | 0.236–0.236 |

### Baseline confusion matrix

| | Predicted 0 | Predicted 1 |
| --- | ---: | ---: |
| Actual 0 | 0 | 38 |
| Actual 1 | 0 | 62 |

## Error-pattern review

False-positive and false-negative counts are stratified by selected measurements; small groups are descriptive only.
Rows missing the selected grouping feature remain in overall metrics but are not assigned to a subgroup.

No additional feature-stratified error analysis was defined for this benchmark.

## Limitations

This benchmark has no intended-use external validation. A dataset hash identifies the downloaded bytes but does not establish representativeness or clinical validity. Bootstrap intervals resample cases within the final evaluation set and do not capture retraining, site, or dataset-selection uncertainty.


## Kidney feature-leakage audit

The target (`class`) is excluded from all model inputs. The current feature set contains no patient identifier or explicit duplicate target field. However, the UCI cohort includes diagnostic measurements (including serum creatinine, albumin, blood counts, and urinalysis) and disease/comorbidity fields (`htn`, `dm`, `cad`, `pe`, `ane`). Their timing relative to the CKD label is not established by this benchmark. The unusually high within-cohort score therefore remains at high risk of target-adjacent or ascertainment leakage and is not evidence of clinical generalization. A prospective assessment-time feature audit and independent cohort are unavailable.


## Regeneration

From the repository root, install `backend/requirements-demo.txt` and run `python -m ai.train_public_diseases`. This downloads the versioned source data, rebuilds artifacts and metrics, and regenerates this report.
