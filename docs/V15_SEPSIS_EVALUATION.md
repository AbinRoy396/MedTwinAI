# ICU label transition • fixed landmark evaluation

PhysioNet Challenge 2019 v1.0.0. Site A supplied development stays. Site B supplied a locked hospital holdout. Only seven test events. This tests a shifted competition label and provides no clinical early-warning validation.

[Target definitions](V15_PREDICTION_TARGETS.md) · [Source and restrictions](V15_DATASET_GOVERNANCE.md) · [Full aggregate results](../ai/v15/sepsis_report.json) · [Coefficients](../ai/v15/sepsis.json)

## Model selection

Training-only median imputation and missingness flags followed by standardization. Logistic regression with L2 regularization, no class weighting. Validation log losses were 0.0662 at C=0.1 and 0.0648 at C=1. Selected C=1. Maximize validation balanced accuracy over thresholds 0.005 to 0.500 in 0.005 increments, taking the lowest tie. Frozen cutoff 0.015. Predict positive at equality. No test optimization. The majority comparator always predicts negative and uses training prevalence (0.0128) as its score. AP is average precision, the stepwise PR area. Precision without positive calls is undefined.

| Sample | N | Positive | Cutoff | Accuracy | Balanced | Precision | Sensitivity | Specificity | F1 | ROC-AUC | AP | Brier | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Training | 1714 | 22 | 0.0150 | 0.7071 | 0.6498 | 0.0257 | 0.5909 | 0.7086 | 0.0492 | 0.6989 | 0.0257 | 0.0126 | 1199 / 493 / 9 / 13 |
| Validation | 436 | 6 | 0.0150 | 0.7317 | 0.8640 | 0.0488 | 1.0000 | 0.7279 | 0.0930 | 0.8857 | 0.0977 | 0.0133 | 313 / 117 / 0 / 6 |
| Validation majority | 436 | 6 | 0.5000 | 0.9862 | 0.5000 | undefined | 0.0000 | 1.0000 | 0.0000 | 0.5000 | 0.0138 | 0.0136 | 430 / 0 / 6 / 0 |
| Held-out | 1313 | 7 | 0.0150 | 0.8165 | 0.6236 | 0.0125 | 0.4286 | 0.8185 | 0.0243 | 0.7193 | 0.0141 | 0.0053 | 1069 / 237 / 4 / 3 |
| Held-out majority | 1313 | 7 | 0.5000 | 0.9947 | 0.5000 | undefined | 0.0000 | 1.0000 | 0.0000 | 0.5000 | 0.0053 | 0.0054 | 1306 / 0 / 7 / 0 |

Both raw accuracy and alert burden matter. The majority comparator achieved higher raw accuracy and zero sensitivity. There were 240 flags among 1,313 eligible stays. Only three matched the positive target and four events were missed. This frequency is unsuitable for operational alerts. The test false-positive rate was 0.1815, false-negative rate 0.5714. These are classification errors against the stated proxy.

## Uncertainty and calibration

Percentile 95% intervals use 997 of 1,000 independent-unit resampling draws with replacement using seed 1515. Exclude resamples with only one class. The model and threshold stay fixed. Rare events make this particularly unstable. Resampling stays does not capture uncertainty across hospitals.

| Metric | Lower | Upper |
|---|---:|---:|
| accuracy | 0.7951 | 0.8355 |
| average precision | 0.0042 | 0.0525 |
| brier | 0.0016 | 0.0091 |
| f1 | 0.0000 | 0.0541 |
| roc auc | 0.5645 | 0.8599 |
| sensitivity | 0.0000 | 0.8197 |
| specificity | 0.7971 | 0.8369 |

| Score bin lower edge | N | Mean score | Event fraction |
|---|---:|---:|---:|
| 0 | 611 | 0.0064 | 0.0016 |
| 0.01 | 673 | 0.0141 | 0.0089 |
| 0.025 | 29 | 0.0293 | 0.0000 |

Bin edges are 0, .01, .025, .05, .1, .2 and 1 inclusive at the end. Empty bins omitted. These empirical fractions and the Brier score are descriptive. No post-hoc recalibration, individual clinical confidence or reliable probability estimate follows.

## Explainability

Global signed standardized logit weights, in descending absolute magnitude. The local explanation multiplies each weight by its standardized value, including missingness. Add intercept -4.5746 and apply the logistic function. Correlated terms, missingness patterns and selection bias prevent causal interpretation.

- Temp missing -0.6647
- Temp 0.2988
- SBP -0.2229
- SBP missing 0.1518
- O2Sat -0.1181
- O2Sat missing -0.1049
- age -0.0717
- Resp 0.0504
- HR 0.0272
- age missing 0.0000
- HR missing 0.0000
- Resp missing 0.0000

## Prespecified descriptive checks

| Sample | N | Positive | Cutoff | Accuracy | Balanced | Precision | Sensitivity | Specificity | F1 | ROC-AUC | AP | Brier | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Fixed threshold | 1313 | 7 | 0.0500 | 0.9947 | 0.5000 | undefined | 0.0000 | 1.0000 | 0.0000 | 0.7193 | 0.0141 | 0.0053 | 1306 / 0 / 7 / 0 |
| Fixed threshold | 1313 | 7 | 0.1000 | 0.9947 | 0.5000 | undefined | 0.0000 | 1.0000 | 0.0000 | 0.7193 | 0.0141 | 0.0053 | 1306 / 0 / 7 / 0 |
| Fixed threshold | 1313 | 7 | 0.5000 | 0.9947 | 0.5000 | undefined | 0.0000 | 1.0000 | 0.0000 | 0.7193 | 0.0141 | 0.0053 | 1306 / 0 / 7 / 0 |

| Last three hours only | 1313 | 7 | 0.0150 | 0.8043 | 0.4753 | 0.0040 | 0.1429 | 0.8078 | 0.0077 | 0.4884 | 0.0061 | 0.0054 | 1055 / 251 / 6 / 1 |

One decision per stay. False flags per eligible stay 0.1805. Estimated proxy lead among three flagged transitions was 13, 13 and 17 hours, median 13. This derives from adding six hours to the first shifted flag relative to the landmark. It is neither observed clinical detection time nor a continuous alarm evaluation. Four proxy events had no warning. The three-hour stress test kept the same eligible stays, scaler and cutoff, detected one event and missed six. No subgroup met the minimum event count. Missing temperature carried a large weight, which may encode workflow. Six validation positives are insufficient to establish threshold stability.

No prospective study, clinical adjudication or treatment-response inference. See [reproduction](V15_REPRODUCIBILITY.md).
