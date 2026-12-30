# v1.6 stroke model comparison

## Target and protocol

The target remains cross-sectional NHANES self-report of ever having had a stroke (MCQ160F). It is not a future-stroke prediction task. The source cohort and original train/validation/test assignment were verified with `scripts.v15_verify.py` against `D:\MedTwinAI-v15`. The test set has 1,109 records and 46 positives. Candidate algorithms were fitted on 3,283 training records. The 1,078-record validation set selected each candidate's threshold and the final candidate using a fixed rule: maximize validation precision subject to sensitivity at least 70%; ties use balanced accuracy, lower Brier score, and threshold. No test labels were used in candidate or threshold selection.

## Result

The best validation candidate under this rule was a class-weighted Random Forest, with validation sensitivity 72.73% and precision 8.28%. On the one final held-out evaluation it had 74.30% accuracy, 65.22% sensitivity, 10.03% precision, and 269 false positives. It missed 16 positive cases.

| Metric | v1.5 logistic baseline | v1.6 best validation candidate | Difference |
|---|---:|---:|---:|
| Accuracy | 62.40% | 74.30% | +11.90 pp |
| Balanced accuracy | 69.99% | 69.96% | -0.03 pp |
| Precision | 8.13% | 10.03% | +1.91 pp |
| Sensitivity | 78.26% | 65.22% | -13.04 pp |
| Specificity | 61.71% | 74.69% | +12.98 pp |
| F1 | 14.72% | 17.39% | +2.67 pp |
| ROC-AUC | 0.7513 | 0.7319 | -0.0194 |
| PR-AUC | 0.0983 | 0.1143 | +0.0160 |
| False positives | 407 | 269 | -138 |
| False negatives | 10 | 16 | +6 |
| Brier score | 0.0389 | 0.1029 | +0.0641 (worse) |
| Test records | 1,109 | 1,109 | same cohort |

Confusion matrices (rows are actual negative/positive, columns predicted negative/positive):

```text
v1.5: [[656, 407], [10, 36]]
v1.6: [[794, 269], [16, 30]]
```

The v1.6 candidate improves raw accuracy, precision, and alert burden, but sensitivity falls below both the 70% aspirational floor and the v1.5 sensitivity. Calibration by Brier score is substantially worse. Therefore this candidate is **not selected as an improved replacement**; the v1.5 model remains the comparator and the stroke objective is unresolved. No confidence interval or paired significance claim is made for this candidate comparison; the candidate screening and final test evaluation must be treated as exploratory after test inspection.

Reproducing the v1.5 verifier independently recalculated the baseline from the saved original model parameters and test rows, matching the metrics above. The candidate experiment and its raw per-candidate validation outputs are in [`../ai/evaluation/v16_stroke_comparison.json`](../ai/evaluation/v16_stroke_comparison.json).
