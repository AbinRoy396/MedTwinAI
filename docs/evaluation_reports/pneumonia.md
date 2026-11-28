# Pneumonia Evaluation Report

**Status:** unvalidated public-data research benchmark. Not for diagnosis, triage, or treatment decisions.

## Dataset and model

- Dataset source: https://zenodo.org/records/10519652/files/pneumoniamnist.npz?download=1
- Dataset version: SHA-256 `e1792d3f03751cb101e99f19a63b3c1941436c988665f47853417b05be250cd8`
- Model version: `3.0`
- Target: PneumoniaMNIST label 1
- Model: logistic regression with training-fold preprocessing
- Features: 784 grayscale pixels (28x28)
- Independent validation: No compatible independent dataset evaluated.

## Exclusions and split

- Exclusions: {"evaluation_rows_after_exclusion": 624, "evaluation_rows_before_exclusion": 624, "exact_training_image_matches": 0}
- Split: {"evaluation_rows": 624, "method": "official PneumoniaMNIST train/test split", "training_rows": 4708}
- Threshold selection: maximize Youden J on five-fold training-only out-of-fold probabilities; selected threshold `0.730`.
- Final evaluation rows were not used to select the threshold: `false`.

## Final evaluation

Positive cases: 390 of 624; operating threshold: `0.730`.

| Metric | Estimate | 95% uncertainty interval |
| --- | ---: | ---: |
| ROC-AUC | 0.924 | 0.896–0.949 |
| Precision | 0.846 | 0.822–0.874 |
| Recall | 0.974 | 0.959–0.990 |
| F1 | 0.906 | 0.889–0.923 |
| Accuracy | 0.873 | Not bootstrapped |
| Brier score | 0.123 | 0.104–0.141 |

### Confusion matrix

Rows are actual labels; columns are predicted labels.

| | Predicted 0 | Predicted 1 |
| --- | ---: | ---: |
| Actual 0 | 165 | 69 |
| Actual 1 | 10 | 380 |

### Calibration

Brier score and fixed-width calibration bins are reported; bins are descriptive and not a calibration guarantee.

| Probability bin | n | Mean predicted | Observed positive fraction |
| --- | ---: | ---: | ---: |
| [0.0, 0.2) | 105 | 0.057 | 0.000 |
| [0.2, 0.4) | 29 | 0.293 | 0.103 |
| [0.4, 0.6) | 31 | 0.502 | 0.194 |
| [0.6, 0.8) | 23 | 0.726 | 0.348 |
| [0.8, 1.0] | 436 | 0.980 | 0.856 |

## Simple baseline

Baseline: DummyClassifier(strategy='prior'), evaluated on the same final split.

| Metric | Estimate | 95% uncertainty interval |
| --- | ---: | ---: |
| ROC-AUC | 0.500 | 0.500–0.500 |
| Precision | 0.625 | 0.625–0.625 |
| Recall | 1.000 | 1.000–1.000 |
| F1 | 0.769 | 0.769–0.769 |
| Accuracy | 0.625 | Not bootstrapped |
| Brier score | 0.248 | 0.248–0.248 |

### Baseline confusion matrix

| | Predicted 0 | Predicted 1 |
| --- | ---: | ---: |
| Actual 0 | 0 | 234 |
| Actual 1 | 0 | 390 |

## Error-pattern review

False-positive and false-negative counts are stratified by selected measurements; small groups are descriptive only.
Rows missing the selected grouping feature remain in overall metrics but are not assigned to a subgroup.

No additional feature-stratified error analysis was defined for this benchmark.

## Limitations

This benchmark has no intended-use external validation. A dataset hash identifies the downloaded bytes but does not establish representativeness or clinical validity. Bootstrap intervals resample cases within the final evaluation set and do not capture retraining, site, or dataset-selection uncertainty.


## Regeneration

From the repository root, install `backend/requirements-demo.txt` and run `python -m ai.train_public_diseases`. This downloads the versioned source data, rebuilds artifacts and metrics, and regenerates this report.
