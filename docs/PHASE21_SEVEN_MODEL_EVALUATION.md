# Phase 21 seven-category model evaluation

Phase 21 adds one public dataset and trains two small tabular baselines plus GPU ECG and pediatric CXR research models. CKD and liver Phase 19 results are carried forward as prior experiments; they were not retrained in Phase 21. All measurements are retrospective research results, not clinical validation.

## Category summary

| Category | Phase 21 data/run | Held-out evidence | Artifact and readiness | Blockers |
|---|---|---|---|---|
| CKD | Reused UCI CKD from Phase 19 at `D:\MedTwinAI-phase19\data\ckd.csv`; no new Phase 21 fit. | Phase 19 CPU age/BP fit: accuracy .674, AUROC .788, AUPRC .906. Missingness-only fit: .698, .836, .907. | Phase 19 offline joblibs `ckd-age_bp.joblib` and `ckd-missingness_only.joblib` were load-checked; no Phase 21 artifact. | No patient IDs or dependable feature/diagnosis timing; missingness-only discrimination and reduced cohort leave leakage and selection concerns unresolved. |
| Diabetes | UCI Early Stage Diabetes dataset 529, downloaded to `D:\MedTwinAI-phase21\data\diabetes_early_stage.csv`; CC BY 4.0. Two CPU fits; no patient identifiers. | Grouped held-out test n=105. Logistic: accuracy .819, AUROC .913, AUPRC .956. Random forest: .924, .963, .983. | Both Phase 21 joblibs were saved, reloaded and exercised against their feature contract; offline only. | Symptom-survey label is not prospective or lab-confirmed diabetes prediction. 520 rows contain 251 unique feature vectors; identical vectors were grouped, but patient independence cannot be established. |
| Heart disease | Reused PTB-XL 1.0.3 subset at `D:\MedTwinAI-phase19\data\ptbxl\benchmark-subset-v1.npz`; new Phase 21 ECG fit on RTX 4050. No new UCI Heart Disease tabular data or fit. | Binary ECG test n=48: accuracy .688, AUROC .783, AUPRC .784, sensitivity .583, specificity .792; confusion TN/FP/FN/TP 19/5/10/14. | Phase 21 ECG weights strict-loaded and produced the expected output shape; offline only. | This is one binary ECG task, not a diagnosis of every heart disease. The separate legacy seven-feature heart artifact versus thirteen-feature request contract remains unresolved and unchanged. |
| Liver disease | Reused UCI ILPD from Phase 19 at `D:\MedTwinAI-phase19\data\ilpd.csv`; no new Phase 21 fit. | Phase 19 CPU logistic: accuracy .720, AUROC .786, AUPRC .897. Forest: .706, .725, .879. | Phase 19 offline joblibs `liver_disease-logistic.joblib` and `liver_disease-forest.joblib` were load-checked; no Phase 21 artifact. | No patient IDs; small cohort, source/population limits, and historical false negatives remain. |
| Lung disease / pneumonia | Reused pediatric PneumoniaMNIST at `D:\MedTwinAI-phase19\data\pneumoniamnist.npz`; new Phase 21 CXR fit on RTX 4050. | Similarity-filtered test n=449: accuracy .835, AUROC .914, AUPRC .903, sensitivity .966, specificity .645; confusion 118/65/9/257. | Phase 21 CXR weights strict-loaded and produced the expected output shape; offline only. | 131 validation and 175 test images were excluded by the existing difference-hash rule. This is not patient linkage; no patient IDs exist. Pediatric 28×28 data do not establish adult or full-resolution performance. |
| Sepsis | No suitable new cohort downloaded or trained; existing synthetic estimator remains. | No clinical-cohort accuracy, AUROC or AUPRC. | Existing software demo is not a trained clinical model or research result. | Needs authorized patient-level time series, prediction-time definition, observation window and outcome timing. |
| Stroke risk | No longitudinal outcome cohort downloaded or trained; existing synthetic estimator remains. | No future-risk metrics. | Existing software demo is not a trained clinical model or research result. | Controlled longitudinal access and adjudicated incident outcomes are unavailable. Cross-sectional classification must not be described as future stroke prediction. |

## Diabetes experiment details

The exact source SHA-256 is `f6bf14c5d2e939feccd78750da2542f131b78d80355ccf35f29554b1f03fcb97`. Labels were 320 Positive and 200 Negative. Duplicate-feature analysis found 251 unique feature vectors, 269 repeated rows, no conflicting labels, and a maximum multiplicity of 16. The fixed seed was 2101. Nested `StratifiedGroupKFold` splits held identical feature vectors together: 298 train, 117 validation and 105 test rows, with 153/49/49 distinct vectors respectively. All preprocessing was fit inside each training pipeline. The final test partition was not used to select models or thresholds; all results use threshold 0.5.

| Baseline | Accuracy | Precision | Sensitivity | Specificity | F1 | AUROC | AUPRC | Brier | TN/FP/FN/TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Training-prevalence dummy | .638 | .638 | 1.000 | .000 | .779 | .500 | .638 | .231 | 0/38/0/67 |
| Logistic regression | .819 | .900 | .806 | .842 | .850 | .913 | .956 | .117 | 32/6/13/54 |
| Random forest | .924 | .984 | .896 | .974 | .938 | .963 | .983 | .080 | 37/1/7/60 |

These metrics measure held-out rows from the same small symptom-survey release. They are not external validation and should not be generalized to all populations or interpreted as prospective clinical performance.

## Artifact records

| Model | External checkpoint | SHA-256 | Load check |
|---|---|---|---|
| UCI 529 logistic | `D:\MedTwinAI-phase21\checkpoints\diabetes\uci_diabetes_529_logistic.joblib` | `5742c028ce42e035633782f9328c69287fbd831b1411b7e4f5a2981b7c9d70d5` | Passed; feature order checked and test probabilities reproduced. |
| UCI 529 random forest | `D:\MedTwinAI-phase21\checkpoints\diabetes\uci_diabetes_529_random_forest.joblib` | `08201353a2732ee40ec64e2151fa60c03318118fefeae7cfaf5a09009a5e3f8d` | Passed; feature order checked and test probabilities reproduced. |
| PTB-XL ECG | `D:\MedTwinAI-phase21\checkpoints\ecg-ptbxl-compact.pt` | `55576c414c2d2385ce163f49309aaea7b2273c5a50105793778de48b99db6d00` | Strict state-dict load; finite `(1, 1)` output. |
| PneumoniaMNIST CXR | `D:\MedTwinAI-phase21\checkpoints\cxr-pneumoniamnist-compact.pt` | `35b5a5831e6e574cf6ae164245c39bb196881024e3f1ec9ed7983b7504628f11` | Strict state-dict load; finite `(1, 1)` output. |

No artifact was added to the production registry or API. The Phase 21 model checkpoints and run logs are outside Git. See the [dataset manifest](PHASE21_DATASET_MANIFEST.md), [GPU report](PHASE21_GPU_ENVIRONMENT.md), and [final report](PHASE21_FINAL_REPORT.md).
