# Diabetes Evaluation Report

**Status:** unvalidated public-data research benchmark. Not for diagnosis, triage, or treatment decisions.

## Dataset and model

- Dataset source: https://openml.org/data/v1/download/37/diabetes.arff
- Dataset version: SHA-256 `4eddd5b2b64679e8888348e306520a393d6a28e1ddc9643cfb76fc5d912d6d40`
- Model version: `3.0`
- Target: OpenML tested_positive
- Model: logistic regression with training-fold preprocessing
- Features: pregnancies, glucose, blood_pressure, skin_thickness, insulin, bmi, diabetes_pedigree, age
- Independent validation: No compatible independent dataset evaluated.

## Exclusions and split

- Exclusions: {"conflicting_feature_groups": 0, "duplicate_rows": 0, "total_excluded": 0}
- Split: {"evaluation_rows": 192, "method": "stratified random holdout", "seed": 42, "test_fraction": 0.25, "training_rows": 576}
- Threshold selection: maximize Youden J on five-fold training-only out-of-fold probabilities; selected threshold `0.290`.
- Final evaluation rows were not used to select the threshold: `false`.

## Final evaluation

Positive cases: 67 of 192; operating threshold: `0.290`.

| Metric | Estimate | 95% uncertainty interval |
| --- | ---: | ---: |
| ROC-AUC | 0.824 | 0.762–0.880 |
| Precision | 0.571 | 0.500–0.642 |
| Recall | 0.776 | 0.672–0.866 |
| F1 | 0.658 | 0.580–0.727 |
| Accuracy | 0.719 | Not bootstrapped |
| Brier score | 0.170 | 0.139–0.202 |

### Confusion matrix

Rows are actual labels; columns are predicted labels.

| | Predicted 0 | Predicted 1 |
| --- | ---: | ---: |
| Actual 0 | 86 | 39 |
| Actual 1 | 15 | 52 |

### Calibration

Brier score and fixed-width calibration bins are reported; bins are descriptive and not a calibration guarantee.

| Probability bin | n | Mean predicted | Observed positive fraction |
| --- | ---: | ---: | ---: |
| [0.0, 0.2) | 85 | 0.090 | 0.082 |
| [0.2, 0.4) | 41 | 0.303 | 0.463 |
| [0.4, 0.6) | 21 | 0.494 | 0.571 |
| [0.6, 0.8) | 23 | 0.703 | 0.565 |
| [0.8, 1.0] | 22 | 0.888 | 0.727 |

## Simple baseline

Baseline: DummyClassifier(strategy='prior'), evaluated on the same final split.

| Metric | Estimate | 95% uncertainty interval |
| --- | ---: | ---: |
| ROC-AUC | 0.500 | 0.500–0.500 |
| Precision | 0.000 | 0.000–0.000 |
| Recall | 0.000 | 0.000–0.000 |
| F1 | 0.000 | 0.000–0.000 |
| Accuracy | 0.651 | Not bootstrapped |
| Brier score | 0.227 | 0.227–0.227 |

### Baseline confusion matrix

| | Predicted 0 | Predicted 1 |
| --- | ---: | ---: |
| Actual 0 | 125 | 0 |
| Actual 1 | 67 | 0 |

## Error-pattern review

False-positive and false-negative counts are stratified by selected measurements; small groups are descriptive only.
Rows missing the selected grouping feature remain in overall metrics but are not assigned to a subgroup.

| Feature | Group | n | False positives | False negatives |
| --- | --- | ---: | ---: | ---: |
| glucose | <100 | 48 | 2 | 2 |
| glucose | 100-125 | 63 | 12 | 8 |
| glucose | >=126 | 80 | 25 | 5 |
| bmi | <25 | 34 | 1 | 1 |
| bmi | 25-29.9 | 44 | 7 | 6 |
| bmi | 30-34.9 | 49 | 10 | 7 |
| bmi | >=35 | 63 | 21 | 1 |

## Limitations

This benchmark has no intended-use external validation. A dataset hash identifies the downloaded bytes but does not establish representativeness or clinical validity. Bootstrap intervals resample cases within the final evaluation set and do not capture retraining, site, or dataset-selection uncertainty.


## Diabetes error-pattern interpretation

Review the false-negative counts in glucose and BMI groups above. Pima labels reflect a historical cohort of adult women of Pima Indian heritage, and these bins do not establish clinical thresholds or generalization to other populations.


## Regeneration

From the repository root, install `backend/requirements-demo.txt` and run `python -m ai.train_public_diseases`. This downloads the versioned source data, rebuilds artifacts and metrics, and regenerates this report.
