# MedTwinAI v1.6.4 final audit

**Research only. Automated ECG diagnosis remains WITHHELD.** No original artifact was replaced. The [inventory](inventory.md) retains 14 technical passes, six failures and eight blockers across 28 originals. Of 18 eligible v1.6.3 benchmarks, nine reached 80%. These are historical benchmarks. All 28 file hashes matched the baseline. The branch, open PR #8 and both successful workflows (49717689653 and 49717684527) pointed to 4607e64 at intake. No intervening change or count discrepancy was found.

Four original models received new paired evaluations. Two used verified subject separation and two used geographically distinct sites with exact predictor screening but no patient keys. Counting the latter brings coverage to 20 distinct models with usable benchmark scores across both audits. Nine of those 20 reached 80% using the previous primary benchmarks plus the new heart sites. Neither new site crossed 80% for either heart model. No original or candidate reached 80% on the new comparisons. Site separation alone cannot establish patient independence. The release ECG probe remains excluded.

## Decisions

| Original | New cohort | Original accuracy | Candidate accuracy (95% interval) | Decision |
|---|---|---:|---:|---|
| 9 heart | Switzerland, 123 | 63.41% | 64.23% (55.28–73.17) | Reject |
| 9 heart | VA, 198 | 65.66% | 68.69% (62.12–75.25) | Reject |
| 19 HGB | Switzerland, 123 | 58.54% | 78.86% (71.54–85.39) | Retain for research |
| 19 HGB | VA, 198 | 57.07% | 75.25% (69.19–81.31) | Retain for research |
| 21 stroke status | NHANES G, 5,315 | 64.52% | 73.25% (72.17–74.49) | Reject |
| 21 lower cutoff | Same G respondents | 64.52% | 52.64% (51.36–54.07) | Reject |
| 26 binary ECG | PTB-XL, 256 | 71.88% | 72.66% (67.58–77.73) | Withhold |

The [paired CSV](comparisons.csv) includes sensitivity, specificity, precision, F1, balanced accuracy, AUROC, average precision, Brier score, ten-bin ECE and TN/FP/FN/TP. Intervals describe individual estimates. No superiority test was performed. Neither threshold variant nor any replacement is authorized for patient care.

## Six failure investigations

The [baseline failure review](../v163_full_revalidation/model_failure_analysis.md) and [original feature contracts](../v163_full_revalidation/model_inventory.json) identify label and preprocessing defects. The [rebuilds](recovery.json) use seven distinct offline artifacts across five parents. Their preprocessing, feature lists, hashes, prevalence, folds and confusion counts are recorded separately. No validation images or synthetic labels were used for training.

| Parent | Root cause and recovery | Outstanding risk |
|---|---|---|
| 1 CKD | Independent label permutation and reversed appetite encoding. The corrected original still had zero specificity. Logistic regression on 300 UCI development rows with good appetite coded 1 reached 99.00% across folds. | 62.7% positive. Obtain a separate cohort with the same 24 measurements and CKD reference standard. |
| 3 CheXpert | Development checkpoint with constant per-label decisions. Local search found 234 validation images, no training JPEGs and a zero-byte full archive. Training metadata cannot supply pixels. | Obtain licensed training studies and a separate patient-held-out site with matching finding labels. Label prevalence varies, so average label accuracy obscures constant decisions. No refit. |
| 4 diabetes | Independently permuted supervision and all-positive decisions. Treat zero in five physiological fields as missing. On 576 development rows (34.9% positive), class weighting raised sensitivity from 58.7% to 69.7% while lowering specificity from 89.6% to 76.8%. | The Pima copy and UCI 529 are unsuitable external tests due to reuse and different inputs respectively. Obtain independently measured glucose, insulin and matching predictors and outcomes. |
| 9 heart | Duplicated Cleveland data, 86 repeated test rows, global scaling and imputation, inconsistent column order. Used the fitted order for the comparator. Rebuilt one-copy logistic pipeline. | Specificity fell from 50.0% to 37.5% in Switzerland and 72.5% to 47.1% at VA. |
| 10 liver | Permuted labels, all 416 positive ILPD cases missed. Rebuilt with male coded 1 and Selector 1 positive. Development prevalence 70.6%. Weighting raised specificity from 10.5% to 76.8% but lowered sensitivity from 93.9% to 57.9%. | Only 323 development rows after exclusions. Obtain an independent liver panel with compatible case ascertainment. |
| 19 tabular HGB | Global imputation reproduced the original predictions. Rebuilt HGB with fold-local preprocessing. Cleveland has 45.9% positives. | VA sensitivity rose from 49.0% to 81.0%, specificity fell from 80.4% to 58.8%. Only eight Swiss negatives. Require new sites with patient identifiers and reliable missing-data definitions before reconsidering. |

## Stroke and ECG

The [stroke results](stroke.json) use self-reported history, with 216 positives (4.06%). The v1.6.3 candidate missed 49 cases versus 36 at baseline. Specificity rose from 63.72% to 73.07%. AUROC stayed near 0.807 and Brier score rose slightly from 0.0365 to 0.0366. The candidate cutoff was higher than the original. A development-only threshold of 0.01846 targeting at least 90% out-of-fold sensitivity reduced misses to 22 but produced 2,495 false positives. Specificity was 0.07% at ages 60 and above. Sensitivity was 68.25% at ages 20–59 versus 98.69% at 60 and above, and 95.24% versus 84.68% for survey sex codes 1 and 2. These exploratory unweighted results cannot support incident-risk prediction.

The [ECG results](ecg.json) use 141 abnormal and 115 normal recordings. The candidate detected eight more positives and generated six more false positives. ECE improved from 0.176 to 0.093. Under added 0.03 mV Gaussian noise, candidate specificity fell from 76.5% to 28.7% and accuracy to 64.45%. At 1.2× gain, accuracy was 72.27%. These are controlled stress tests. Binary outputs support normal and abnormal metrics plus label-stratified abnormal-versus-normal screens. MI, CD, STTC and HYP can overlap. The screens cannot identify a specific pathology. The separate five-output release checkpoint has no verified training exclusions.

## Clinical safeguards and residual risks

Authenticated clinicians can append research annotations scoped to a patient and recording. The server supplies identity, timestamp and review ID. A composite foreign key enforces the link. PostgreSQL triggers reject updates, deletes and truncation, including deletion cascades affecting reviews. Plan retention and administrative erasure procedures before deployment. Privileged database owners remain a trust boundary. The API supports history offsets beyond the newest 50 shown in the panel. Review writes share the audit transaction. Missing or inadequate measurements permit follow-up or uninterpretable annotations only. Neither review nor model evaluation issues a diagnostic approval. Clinical validation, prospective monitoring and approval remain outstanding.

See the [eight blockers](blockers.md), [provenance and reproducibility](methods.md) and [test record](verification.md).
