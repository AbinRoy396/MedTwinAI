# Phase 19 seven-model evaluation

Phase 19 experiments are offline. Existing production artifacts, thresholds, and readiness decisions load through the original registry. The experiment artifacts are versioned independently in `D:/MedTwinAI-phase19/results` and are outside Git.

## New CPU tabular fits

Reproduce using `python -m scripts.phase19_tabular D:/MedTwinAI-phase19/data D:/MedTwinAI-phase19/results`. Seed 1907. Deduplicate exact model-feature rows and remove label-conflicting groups before separate train, validation and test partitions. CKD also removes aliases of age and blood pressure before splitting, which reduces the analyzed cohort and limits comparisons with the historical 400-row benchmark. The learned pipelines operate only on the training partition. The validation rule maximizes sensitivity subject to specificity of at least 0.60 on a fixed grid. This requirement applies to validation and can fail on test. This rule does not change the current release thresholds.

| New fit | Train / validation / test | Accuracy | Precision | Sensitivity | Specificity | F1 | AUROC | AP | Brier | TN / FP / FN / TP |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CKD age and BP | 96 / 32 / 43 | .674 | .941 | .552 | .929 | .696 | .788 | .906 | .190 | 13 / 1 / 13 / 16 |
| CKD missingness only | 96 / 32 / 43 | .698 | .944 | .586 | .929 | .723 | .836 | .907 | .181 | 13 / 1 / 12 / 17 |
| ILPD balanced logistic | 320 / 107 / 143 | .720 | .837 | .755 | .634 | .794 | .786 | .897 | .202 | 26 / 15 / 25 / 77 |
| ILPD balanced forest | 320 / 107 / 143 | .706 | .783 | .814 | .439 | .798 | .725 | .879 | .186 | 18 / 23 / 19 / 83 |

Tabular fit and validation took approximately 0.05 to 0.21 seconds per experiment on CPU. JSON stores the prior baseline, validation scores, thresholds, elapsed time and artifact checksums. Brier scores characterize retrospective score error; the new models have no estimated clinical calibration.

CKD missingness remained predictive on the same restricted split. It does not show that age/BP are adequate prospective inputs or establish when any measurement was ordered relative to diagnosis. ILPD sensitivity and specificity trade off substantially, with both models still missing positives. This is a new row split, so a comparison against the previous artifact's differently split test is descriptive. Patient grouping and external validation remain unavailable for both collections.

## Category status

| Category | Phase 19 evidence | Blockers |
| --- | --- | --- |
| CKD | Two new CPU fits and original eligible artifact replay | Diagnosis timing, sampling effects, case definition and patient grouping. |
| Diabetes | Historical artifact only, 71.9% prior accuracy | Exact reuse terms unresolved. Population and OGTT acquisition limits remain. |
| Heart | Existing seven-input heart artifact and isolated route are retained. The ECG experiment is a separate task. | Avoid mapping the legacy thirteen-field schema to a different artifact or deriving undocumented inputs. |
| Liver | Two new CPU fits and original eligible artifact replay | Substantial false negatives, small cohort, source/site generalizability and feature timing. |
| Lung | Fixed pediatric pneumonia artifact and compact offline experiment | Near duplicates, unknown patient linkage and no adult transfer. |
| Sepsis | Synthetic estimator only | Time-indexed and patient-grouped outcome protocol required before replacing any estimator. |
| Stroke | Synthetic estimator only | Controlled longitudinal cohort with adjudicated incident outcomes and follow-up. Cross-sectional classification cannot establish future risk. |

Registry decision: preserve all seven existing releases. The Phase 19 CKD, ILPD, ECG and CXR fits stay in offline research output. Their evaluation cannot yet support a stable new patient-facing feature contract or clinical readiness. The existing explicitly isolated seven-feature heart endpoint remains the only new-style contract from the preceding phase.

## Reproducibility and interpretation addendum

Latest verified ECG checkpoint SHA-256: `179c820d2ac39735f488c1037c9bde9e464370cead3136105e234d59340a08a8`. Latest verified CXR checkpoint SHA-256: `a1e08a41aee3772e891cd02763fd60a840ec209acea92f38865cfe399b85eebd`. Repeat runs with seed 1907 produced tensor-by-tensor identical ECG and CXR state dictionaries; checkpoint file hashes differed because serialized files are not byte-identical. Treat the tensor comparison, not file hash equality, as the repeatability check. Results and artifacts remain local and untracked.

No prospective or external validation was performed. CKD's missingness-only score (AUROC .836) is evidence that collection/missingness patterns are predictive in this small retrospective split; it does not establish prospective disease signal. The reduced CKD cohort and absent measurement/diagnosis timing prevent resolving leakage. ILPD has no patient IDs, and both sensitivity-oriented models have substantial false positives or false negatives. The pediatric CXR split is not patient-grouped; image-hash screening cannot verify patient independence, and the dataset does not establish adult pneumonia performance. Diabetes, sepsis and stroke did not receive new fits. Stroke and sepsis remain synthetic estimators only.

The older heart artifact remains a seven-feature model while the public legacy request schema contains thirteen features. The existing isolated route is explicitly seven-feature and rejects missing inputs; no values are fabricated or padded, and no compatibility contract was replaced. The new PTB-XL ECG experiment has a distinct signal-input contract and must not be interpreted as general heart-disease diagnosis.
