# v1.7 recovery experiments · development only

Four new candidate artifacts cover five failed parents. No clinical promotion. See the common [original inventory](../v165/inventory.json), [candidate ledger](../v165/candidates.json), [safety and release decision](../v165/README.md) and [verification](../v165/verification.md). The [experiment record](experiments.json) contains per-fold estimator choices, inner loss, score and file hashes, confusion counts, calibration, uncertainty and frozen heart site comparisons.

| Task | Rows | Accuracy | Balanced accuracy | Sensitivity | Specificity | AUROC | Brier |
|---|---:|---:|---:|---:|---:|---:|---:|
| UCI CKD | 300 | 99.67% | 99.73% | 99.47% | 100% | 1.000 | .004 |
| Pima diabetes | 576 | 77.08% | 72.13% | 55.72% | 88.53% | .822 | .160 |
| ILPD liver | 323 | 69.04% | 52.89% | 92.11% | 13.68% | .720 | .185 |
| Cleveland coronary disease | 303 | 81.85% | 81.42% | 76.26% | 86.59% | .888 | .132 |

The first three releases used independently shuffled training labels. Reuse the observed labels, CKD appetite encoding, ILPD case mapping, missing-value handling and holdout exclusions from [v1.6.4](../v164/methods.md). Both heart releases used whole-cohort preprocessing, and row 9 also duplicated Cleveland and misreported column order. The replacement uses one Cleveland copy. Preserve the fitted column order for replays.

Four outer and four inner stratified folds group exact predictors. Logistic regression at C 0.03, 0.3 and 1, ExtraTrees and histogram gradient boosting compete by inner Brier loss in that order. Mean imputation, missing indicators and scaling fit inside folds. The 0.5 cutoff was fixed. Selection by probability error is insufficient for operating-point acceptance. No post-hoc recalibration using the holdouts. Development confidence intervals describe the fixed out-of-fold predictions and omit refit variation. Independent CKD, diabetes and liver cohorts remain unavailable. Low diabetes sensitivity and liver specificity preclude acceptance. Check the possibility of referral bias and missingness shortcuts even for near-perfect CKD performance.

## Heart site replay

Both frozen v1.6.4 candidates reproduced their exact test score hashes on both [UCI sites](https://archive.ics.uci.edu/dataset/45/heart+disease). The two preexisting study sites were excluded from tuning. Refer to the [original-versus-candidate CSV](../v164/comparisons.csv) and new subgroup metrics. Exact predictor overlap with Cleveland was excluded, and two VA duplicate rows removed. There are no patient keys. The newer nested-CV candidate awaits another site.

The HGB replay retained 78.86% accuracy in Switzerland and 75.25% at VA. VA sensitivity increased from 49.0% to 81.0% while specificity fell from 80.4% to 58.8%. Only eight Swiss negatives support the estimated specificity. The logistic rebuild also lost specificity at both sites. Age and sex strata with fewer than five in either class were suppressed. No replacement is approved.

## CheXpert and reproducibility

Row 3 remains a constant-decision development checkpoint. Only 234 validation JPEGs were present locally, without authorized training studies. Obtain training access through the [Stanford dataset provider](https://stanfordmlgroup.github.io/competitions/chexpert/), verify terms and matched finding definitions, and reserve a separate test site. No validation image was used to train the model.

All four joblib artifacts gave identical development probabilities after reload. Reserializing each produced different bytes. File identity therefore requires the exact stored artifact and digest. Preserve the private originals. Treat fresh fits as separate builds, even with seed 170 and one worker. No binary is included in Git.
