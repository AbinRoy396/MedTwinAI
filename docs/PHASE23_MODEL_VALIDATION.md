# Phase 23 seven-category model validation

The results below come from the Phase 22 run logs and an independent Phase 23 replay of the saved artifacts on the exact recorded held-out partitions. No model was trained, retuned or threshold-selected in Phase 23. All values are retrospective benchmark results, not clinical validation.

| Category | Dataset and Phase 22 task | Training / Phase 22 device | Held-out accuracy / AUROC / AUPRC | Phase 23 artifact validation | Blocker |
|---|---|---|---|---|---|
| CKD | UCI CKD, `D:\MedTwinAI-phase19\data\ckd.csv`, 400 rows | New ExtraTrees fit, CPU; n=100 test | .970 / 1.000 / 1.000 | Artifact hash matched; 24-feature contract loaded; all metrics reproduced exactly | No patient IDs or collection timing; very high score remains leakage/missingness suspect |
| Diabetes | UCI Early Stage Diabetes 529, `D:\MedTwinAI-phase21\data\diabetes_early_stage.csv`; grouped feature profiles, no patient IDs | New ExtraTrees fit, CPU; n=105 test | .829 / .958 / .980 | Artifact hash and 16-feature contract matched; all metrics reproduced exactly | Symptom-survey label; feature-profile grouping is not patient grouping |
| Heart | PTB-XL 1.0.3 bounded patient-grouped ECG subset, `D:\MedTwinAI-phase19\data\ptbxl\benchmark-subset-v1.npz` | New compact binary ECG model, RTX 4050 CUDA; n=48 test | .708 / .781 / .783 | Checkpoint SHA-256 matched; strict state-dict load; CPU replay metrics matched within 1e-8 absolute tolerance | ECG abnormal-record classification is not broad heart disease; no external validation |
| Liver disease | UCI ILPD, `D:\MedTwinAI-phase19\data\ilpd.csv`; exact duplicates removed | New ExtraTrees fit, CPU; n=143 test | .762 / .781 / .898 | Artifact hash and 10-feature contract matched; all metrics reproduced exactly | 20 of 102 held-out positives missed; no patient IDs or external cohort |
| Lung / pneumonia | Pediatric 28×28 PneumoniaMNIST, `D:\MedTwinAI-phase19\data\pneumoniamnist.npz`; filtered test n=449 | New compact CXR model, RTX 4050 CUDA; n=449 test | .835 / .915 / .904 | Checkpoint SHA-256 matched; strict state-dict load; CPU replay metrics matched within 1e-8 absolute tolerance | Pediatric benchmark only; difference-hash filtering cannot prove patient independence |
| Sepsis | No real cohort acquired or evaluated | No clinical-cohort training | Not available | Existing registry entry is synthetic-demo only | Need an approved time-series cohort and prediction-time/outcome protocol |
| Stroke risk | No longitudinal incident-stroke cohort acquired or evaluated | No clinical-cohort training | Not available | Existing registry entry is synthetic-demo only | Need controlled cohort access, incident outcomes, follow-up and censoring rules |

The accuracy, AUROC and AUPRC values are the actual saved test metrics. Phase 23 compared every metric in the run log, including confusion counts, calibration and Brier score. Tabular metrics were identical; the two image models differed only by floating-point CPU-versus-CUDA Brier rounding below 1e-8.

No Phase 22 checkpoint was added to the active registry, release manifest, API, or frontend. The seven current release artifacts remain `candidate_unvalidated` or `synthetic_demo`; model readiness is not clinical approval. See [artifact audit](PHASE23_ARTIFACT_REGISTRY.md) and [model-improvement review](PHASE23_MODEL_IMPROVEMENT_REVIEW.md).
