# Stroke history • cross-sectional classification

CDC NHANES 2015–16. Predict the recorded yes/no response at survey completion. No future stroke horizon. The test is internal to one survey cycle. No external cohort was assessed.

[Target definitions](V15_PREDICTION_TARGETS.md) · [Source and restrictions](V15_DATASET_GOVERNANCE.md) · [Full aggregate results](../ai/v15/stroke_report.json) · [Coefficients](../ai/v15/stroke.json)

## Model selection

Training-only median imputation and missingness flags followed by standardization. Logistic regression with L2 regularization, no class weighting. Validation log losses were 0.1212 at C=0.1 and 0.1214 at C=1. Selected C=0.1. Maximize validation balanced accuracy over thresholds 0.005 to 0.500 in 0.005 increments, taking the lowest tie. Frozen cutoff 0.03. Predict positive at equality. No test optimization. The majority comparator always predicts negative and uses training prevalence (0.0362) as its score. AP is average precision, the stepwise PR area. Precision without positive calls is undefined.

| Sample | N | Positive | Cutoff | Accuracy | Balanced | Precision | Sensitivity | Specificity | F1 | ROC-AUC | AP | Brier | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Training | 3283 | 119 | 0.0300 | 0.6278 | 0.7381 | 0.0780 | 0.8571 | 0.6192 | 0.1431 | 0.7949 | 0.1087 | 0.0335 | 1959 / 1205 / 17 / 102 |
| Validation | 1078 | 33 | 0.0300 | 0.6475 | 0.7301 | 0.0673 | 0.8182 | 0.6421 | 0.1244 | 0.7756 | 0.1349 | 0.0283 | 671 / 374 / 6 / 27 |
| Validation majority | 1078 | 33 | 0.5000 | 0.9694 | 0.5000 | undefined | 0.0000 | 1.0000 | 0.0000 | 0.5000 | 0.0306 | 0.0297 | 1045 / 0 / 33 / 0 |
| Held-out | 1109 | 46 | 0.0300 | 0.6240 | 0.6999 | 0.0813 | 0.7826 | 0.6171 | 0.1472 | 0.7513 | 0.0983 | 0.0389 | 656 / 407 / 10 / 36 |
| Held-out majority | 1109 | 46 | 0.5000 | 0.9585 | 0.5000 | undefined | 0.0000 | 1.0000 | 0.0000 | 0.5000 | 0.0415 | 0.0398 | 1063 / 0 / 46 / 0 |

Both raw accuracy and alert burden matter. The majority comparator achieved higher raw accuracy and zero sensitivity. The fitted rule flagged 443 of 1,109, including 407 false positives, and missed ten reported histories. The high false-positive count rules out using this output for screening. The test false-positive rate was 0.3829, false-negative rate 0.2174. These are classification errors against the stated proxy.

## Uncertainty and calibration

Percentile 95% intervals use 1,000 independent-unit resampling draws with replacement using seed 1515. Exclude resamples with only one class. The model and threshold stay fixed. These are sample-conditional intervals without survey design adjustments.

| Metric | Lower | Upper |
|---|---:|---:|
| accuracy | 0.5969 | 0.6537 |
| average precision | 0.0664 | 0.1477 |
| brier | 0.0290 | 0.0498 |
| f1 | 0.1055 | 0.1913 |
| roc auc | 0.6852 | 0.8143 |
| sensitivity | 0.6596 | 0.9024 |
| specificity | 0.5883 | 0.6473 |

| Score bin lower edge | N | Mean score | Event fraction |
|---|---:|---:|---:|
| 0 | 309 | 0.0065 | 0.0097 |
| 0.01 | 309 | 0.0162 | 0.0194 |
| 0.025 | 195 | 0.0363 | 0.0359 |
| 0.05 | 193 | 0.0686 | 0.0933 |
| 0.1 | 97 | 0.1299 | 0.1237 |
| 0.2 | 6 | 0.2741 | 0.0000 |

Bin edges are 0, .01, .025, .05, .1, .2 and 1 inclusive at the end. Empty bins omitted. These empirical fractions and the Brier score are descriptive. No post-hoc recalibration, individual clinical confidence or reliable probability estimate follows.

## Explainability

Global signed standardized logit weights, in descending absolute magnitude. The local explanation multiplies each weight by its standardized value, including missingness. Add intercept -3.7961 and apply the logistic function. Correlated terms, missingness patterns and selection bias prevent causal interpretation.

- age 0.8016
- hypertension 0.4349
- survey_sex -0.1121
- bmi missing 0.1046
- bmi -0.0521
- hypertension missing -0.0400
- age missing 0.0000
- survey_sex missing 0.0000

## Prespecified descriptive checks

| Sample | N | Positive | Cutoff | Accuracy | Balanced | Precision | Sensitivity | Specificity | F1 | ROC-AUC | AP | Brier | TN / FP / FN / TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Fixed threshold | 1109 | 46 | 0.0500 | 0.7457 | 0.7010 | 0.1014 | 0.6522 | 0.7498 | 0.1754 | 0.7513 | 0.0983 | 0.0389 | 797 / 266 / 16 / 30 |
| Fixed threshold | 1109 | 46 | 0.1000 | 0.8873 | 0.5876 | 0.1165 | 0.2609 | 0.9144 | 0.1611 | 0.7513 | 0.0983 | 0.0389 | 972 / 91 / 34 / 12 |
| Fixed threshold | 1109 | 46 | 0.5000 | 0.9585 | 0.5000 | undefined | 0.0000 | 1.0000 | 0.0000 | 0.7513 | 0.0983 | 0.0389 | 1063 / 0 / 46 / 0 |
| age 60 plus | 379 | 34 | 0.0300 | 0.1636 | 0.5141 | 0.0922 | 0.9412 | 0.0870 | 0.1680 | 0.5667 | 0.1085 | 0.0829 | 30 / 315 / 2 / 32 |
| age under 60 | 730 | 12 | 0.0300 | 0.8630 | 0.6026 | 0.0417 | 0.3333 | 0.8719 | 0.0741 | 0.6717 | 0.0474 | 0.0160 | 626 / 92 / 8 / 4 |
| hypertension | 409 | 29 | 0.0300 | 0.2469 | 0.5470 | 0.0785 | 0.8966 | 0.1974 | 0.1444 | 0.6059 | 0.0988 | 0.0664 | 75 / 305 / 3 / 26 |
| no hypertension | 697 | 17 | 0.0300 | 0.8436 | 0.7191 | 0.0893 | 0.5882 | 0.8500 | 0.1550 | 0.7710 | 0.2203 | 0.0229 | 578 / 102 / 7 / 10 |
| sex 1 | 529 | 20 | 0.0300 | 0.6106 | 0.7256 | 0.0773 | 0.8500 | 0.6012 | 0.1417 | 0.7948 | 0.1061 | 0.0351 | 306 / 203 / 3 / 17 |
| sex 2 | 580 | 26 | 0.0300 | 0.6362 | 0.6813 | 0.0852 | 0.7308 | 0.6318 | 0.1526 | 0.7187 | 0.1057 | 0.0423 | 350 / 204 / 7 / 19 |


Subgroups require ten positives and ten negatives. These unadjusted differences cannot establish clinical effects or fairness. Survey sex uses the source codes. Recall bias, survivor selection, post-event covariates and unmeasured confounding limit application.

No prospective study, clinical adjudication or treatment-response inference. See [reproduction](V15_REPRODUCIBILITY.md).
