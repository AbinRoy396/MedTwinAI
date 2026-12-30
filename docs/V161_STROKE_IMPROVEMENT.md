# v1.6.1 stroke improvement evaluation

## Task and protocol

This is cross-sectional classification of self-reported **ever having had a stroke** in NHANES MCQ160F, not prediction of a future event. The original v1.5 test set has 1109 people and only 46 positive cases. The candidate and threshold were selected using train/validation only; this uses the recorded test split once for final comparison. No candidate was deployed.

| Metric | Original | Candidate | Difference |
|---|---:|---:|---:|
| Accuracy | 0.6240 | 0.7430 | +0.1190 |
| Sensitivity | 0.7826 | 0.6522 | -0.1304 |
| Precision | 0.0813 | 0.1003 | +0.0191 |
| False positives | 407 | 269 | -138 |
| False negatives | 10 | 16 | +6 |
| Brier score | 0.03886 | 0.10291 | +0.06405 |
| Specificity | 0.6171 | 0.7469 | +0.1298 |
| AUROC | 0.7513 | 0.7319 | -0.0194 |

Original confusion matrix: `[[656, 407], [10, 36]]`; candidate: `[[794, 269], [16, 30]]`.

## Paired statistical comparison

On paired test subjects, candidate-minus-original accuracy difference is +0.1190 (95% percentile-bootstrap CI +0.0983 to +0.1398); sensitivity difference is -0.1304 (CI -0.2391 to -0.0435; only 46 positive subjects); specificity difference is +0.1298 (CI +0.1091 to +0.1515); false-positive difference is -138 (CI -161 to -116); false-negative difference is +6 (CI +2 to +11); Brier difference is +0.06405 (CI +0.05415 to +0.07379). Exact paired McNemar p for accuracy discordance is 6.70e-30. These describe this benchmark split; the small positive denominator makes sensitivity imprecise and no result establishes clinical benefit.

**Decision: retain the original model.** Candidate accuracy is higher and false positives are lower, but sensitivity falls below 78.26%, false negatives increase, and Brier score worsens. It fails the stated acceptance gate. No recalibration or threshold was chosen using the final test set. See `v161_stroke_comparison.json` for split counts, bootstrap method, confidence intervals, and exact metrics. The paired metric plot is `images/v161_stroke_metrics.svg`.
