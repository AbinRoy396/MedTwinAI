# Phase 22 leakage and validation assessment

## Split design and remaining independence limits

| Dataset/task | Split approach | What it prevents | What it cannot establish |
|---|---|---|---|
| UCI dataset 529 diabetes | Reused Phase 21 nested `StratifiedGroupKFold` indices (split seed 2101); all identical 16-feature vectors stay in one partition. Model seed 2201. | Exact duplicate-profile leakage between train, validation and test | Patient-level independence, because the release has no patient IDs; prospective prediction or external transport |
| UCI CKD | Removed exact duplicate and conflicting-label feature groups; stratified train/validation/test, seed 2201 | Exact repeated feature rows across partitions | Patient-level separation or collection-time separation; no identifiers or timestamp |
| UCI ILPD | Removed 13 exact duplicates; stratified train/validation/test, seed 2201 | Exact duplicate rows across partitions | Patient independence, repeated-subject or time independence; no identifiers |
| PTB-XL bounded ECG | Existing patient-grouped subset and official folds; fixed 128/40/48 train/validation/test | The same known patient appearing in more than one partition within the subset | Independent institution, broad disease coverage or external validation |
| PneumoniaMNIST | Official partitions plus difference-hash exclusion of images similar to earlier partitions; 131 validation and 175 test images excluded | Some near-identical image reuse under the configured image hash | Patient overlap. The release has no patient identifiers; image hashes are only a heuristic |

## CKD: unusually strong scores remain suspect

The new selected full-feature ExtraTrees run yielded n=100, accuracy .970, AUROC 1.000 and AUPRC 1.000 (three false negatives). Exact duplicate screening found no repeated or conflicting full feature profiles before splitting, but did not solve patient separation or temporal leakage. Validation scores were also near perfect for ExtraTrees and random forest. The reduced age/BP logistic comparison was substantially lower (validation balanced accuracy .650); missingness-only logistic achieved .778. This gap is consistent with the model relying on other dataset features or collection patterns, not evidence that the high result is clinically predictive.

The 24 inputs include coded hypertension and diabetes, urine specific gravity/albumin, hemoglobin/packed cell volume and chemistry measures. Feature importance in the selected tree model was highest for `htn` (.163), `sg` (.160), `dm` (.146), `al` (.105) and `hemo` (.105). The source does not establish that these were measured before the diagnostic label or independent of clinicians' diagnostic process. The model was **not** promoted, and the high score is not used as a claim of CKD performance.

## Diabetes: duplicate profile grouping is not patient grouping

The symptom-survey set contains 520 rows but only 251 unique feature vectors (269 repeated rows), with no conflicting duplicate labels. Grouping by all input features avoids exact-vector leakage and reuses the established Phase 21 split. This does not identify whether different, nonidentical rows came from the same person. Symptoms may be recorded after a diagnosis; outcome timing and the meaning of the survey label are not sufficiently specified to treat this as prospective diabetes-risk prediction.

The selected Phase 22 operating threshold (.15) was selected on validation with a specificity floor, not test data. At test time sensitivity was .955 but specificity .605. The Phase 21 RF result at threshold .5 had higher accuracy, so Phase 22 does not claim an accuracy improvement.

## Liver, ECG and CXR limits

- **Liver:** the 13 duplicate rows were removed; patient IDs and external cohort are absent. The selected operating point still missed 20 of 102 test positives. ILPD is a small single-source classification benchmark and offers no proof of incident disease or broad population performance.
- **ECG:** patient grouping is available for the bounded PTB-XL subset; the held-out n=48 remains small and one binary task. The result is not a general heart disease diagnosis and is not interchangeable with the seven-feature tabular heart artifact.
- **CXR:** image-level near-duplicate screening removes some suspicious images but cannot establish subject separation. The benchmark is pediatric, grayscale and 28×28. It does not validate adult pneumonia or general lung findings.

## Evaluation controls and open work

Training preprocessing was fit only on training partitions. Candidate selection and thresholds used validation partitions, and test metrics were emitted only for the selected tabular model. The same test procedure was used by the existing imaging script, selecting checkpoints by validation AUROC. All comparisons retain a training-prevalence baseline in their run logs.

No confidence interval is presented as patient-level uncertainty when identifiers are missing. No independent external validation, temporal validation, site transfer or prospective evaluation was performed. Before any clinical interpretation, the team needs patient identifiers, index-time definitions, feature availability at prediction time, independent cohorts, subgroup adequacy and a prespecified evaluation protocol. No fabricated data or predictions were used.
