# V3.1 independent validation

The [frozen cycle L protocol](V31_SURVEY_LOCK.md) preceded access. Four public files joined by unique SEQN. Of 11,933 entries, 6,053 met criteria. No survey key intersection with I or J. Cross-cycle person linkage unavailable. No independent acceptance. Results are unweighted descriptions of prior status. [Files, thresholds, calibration, 1,000-draw intervals](../ai/evaluation/v31/survey.json). No further tuning on this cycle.

ID | Group | N | Accuracy / sensitivity / specificity | AUROC | AP | Brier | TN FP FN TP
---|---|---|---|---|---|---|---
21 | all | 6053 | 0.549 / 0.846 / 0.534 | 0.7585 | 0.1167 | 0.0425 | [3084, 2689, 43, 237]
21 | under60 | 3287 | 0.846 / 0.561 / 0.852 | 0.8101 | 0.0722 | 0.0192 | [2745, 476, 29, 37]
21 | older | 2766 | 0.195 / 0.935 / 0.133 | 0.6372 | 0.1265 | 0.0701 | [339, 2213, 14, 200]
21 | sex1 | 2713 | 0.503 / 0.894 / 0.481 | 0.7593 | 0.1203 | 0.0478 | [1237, 1334, 15, 127]
21 | sex2 | 3340 | 0.586 / 0.797 / 0.577 | 0.7531 | 0.1199 | 0.0382 | [1847, 1355, 28, 110]
28 | all | 6053 | 0.818 / 0.425 / 0.837 | 0.7566 | 0.1144 | 0.2114 | [4830, 943, 161, 119]
28 | under60 | 3287 | 0.980 / 0.000 / 1.000 | 0.8126 | 0.0765 | 0.0852 | [3221, 0, 66, 0]
28 | older | 2766 | 0.625 / 0.556 / 0.630 | 0.6297 | 0.1242 | 0.3614 | [1609, 943, 95, 119]
28 | sex1 | 2713 | 0.814 / 0.423 / 0.836 | 0.7562 | 0.1199 | 0.2156 | [2149, 422, 82, 60]
28 | sex2 | 3340 | 0.820 / 0.428 / 0.837 | 0.7565 | 0.1183 | 0.208 | [2681, 521, 79, 59]

Models 2 and 22 need a new CKD panel, 5 a compatible diabetes cohort, 8 reconciled cardiac sites, 16 a linked pediatric panel and 24 new liver records. See [planning counts](V25_MODEL_RESULTS.md).
