# Liver disease Evaluation Report

**Status:** unvalidated public-data research benchmark. Not for diagnosis, triage, or treatment decisions.

## Dataset and model

- Dataset source: https://archive.ics.uci.edu/static/public/225/data.csv
- Dataset version: SHA-256 `dbb065e6bf2b226b6d9c04f066ddc0b45173861dfb3a4df83f3710d3927ef5de`
- Model version: `3.0`
- Target: ILPD Selector=1
- Model: logistic regression with training-fold preprocessing
- Features: age, gender, total_bilirubin, direct_bilirubin, alkaline_phosphotase, sgpt, sgot, total_proteins, albumin, ag_ratio
- Independent validation: No compatible independent dataset evaluated.

## Exclusions and split

- Exclusions: {"conflicting_feature_groups": 0, "duplicate_rows": 13, "total_excluded": 13}
- Split: {"evaluation_rows": 143, "method": "stratified random holdout", "seed": 42, "test_fraction": 0.25, "training_rows": 427}
- Threshold selection: maximize Youden J on five-fold training-only out-of-fold probabilities; selected threshold `0.745`.
- Final evaluation rows were not used to select the threshold: `false`.

## Final evaluation

Positive cases: 102 of 143; operating threshold: `0.745`.

| Metric | Estimate | 95% uncertainty interval |
| --- | ---: | ---: |
| ROC-AUC | 0.752 | 0.672–0.827 |
| Precision | 0.937 | 0.877–0.986 |
| Recall | 0.578 | 0.480–0.676 |
| F1 | 0.715 | 0.627–0.791 |
| Accuracy | 0.671 | Not bootstrapped |
| Brier score | 0.173 | 0.153–0.194 |

### Confusion matrix

Rows are actual labels; columns are predicted labels.

| | Predicted 0 | Predicted 1 |
| --- | ---: | ---: |
| Actual 0 | 37 | 4 |
| Actual 1 | 43 | 59 |

### Calibration

Brier score and fixed-width calibration bins are reported; bins are descriptive and not a calibration guarantee.

| Probability bin | n | Mean predicted | Observed positive fraction |
| --- | ---: | ---: | ---: |
| [0.2, 0.4) | 6 | 0.357 | 0.667 |
| [0.4, 0.6) | 36 | 0.521 | 0.556 |
| [0.6, 0.8) | 48 | 0.694 | 0.542 |
| [0.8, 1.0] | 53 | 0.924 | 0.981 |

## Simple baseline

Baseline: DummyClassifier(strategy='prior'), evaluated on the same final split.

| Metric | Estimate | 95% uncertainty interval |
| --- | ---: | ---: |
| ROC-AUC | 0.500 | 0.500–0.500 |
| Precision | 0.713 | 0.713–0.713 |
| Recall | 1.000 | 1.000–1.000 |
| F1 | 0.833 | 0.833–0.833 |
| Accuracy | 0.713 | Not bootstrapped |
| Brier score | 0.205 | 0.205–0.205 |

### Baseline confusion matrix

| | Predicted 0 | Predicted 1 |
| --- | ---: | ---: |
| Actual 0 | 0 | 41 |
| Actual 1 | 0 | 102 |

## Error-pattern review

False-positive and false-negative counts are stratified by selected measurements; small groups are descriptive only.
Rows missing the selected grouping feature remain in overall metrics but are not assigned to a subgroup.

| Feature | Group | n | False positives | False negatives |
| --- | --- | ---: | ---: | ---: |
| total_bilirubin | <1 | 68 | 2 | 30 |
| total_bilirubin | 1-1.99 | 26 | 1 | 9 |
| total_bilirubin | 2-2.99 | 13 | 1 | 3 |
| total_bilirubin | >=3 | 36 | 0 | 1 |
| albumin | <3.5 | 88 | 3 | 25 |
| albumin | 3.5-3.99 | 25 | 1 | 6 |
| albumin | >=4 | 30 | 0 | 12 |

## Limitations

This benchmark has no intended-use external validation. A dataset hash identifies the downloaded bytes but does not establish representativeness or clinical validity. Bootstrap intervals resample cases within the final evaluation set and do not capture retraining, site, or dataset-selection uncertainty.


## Liver error-pattern interpretation

Review the false-positive and false-negative counts by bilirubin and albumin above. The highly imbalanced error burden should be interpreted in the context of this regional cohort and label definition; independent compatible data were not evaluated.


## Regeneration

From the repository root, install `backend/requirements-demo.txt` and run `python -m ai.train_public_diseases`. This downloads the versioned source data, rebuilds artifacts and metrics, and regenerates this report.
