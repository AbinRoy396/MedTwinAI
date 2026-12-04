# Phase 22 initial audit

## Scope and evidence

This audit inspected the current Phase 19/21 reports, offline training scripts and run JSON, dataset files, checkpoint hashes, model registry/release manifest, database migration 012 and authenticated workspace tests. New run logs and weights are in the external `D:\MedTwinAI-phase22` workspace, not Git. Dataset paths and SHA-256 values were checked against the existing external Phase 19/21 workspaces. No model file was treated as proof of training without its matching run log and evaluation.

| Category or task | Existing evidence before Phase 22 | Phase 22 action | Remaining concern / state |
|---|---|---|---|
| CKD tabular | UCI CKD and prior Phase 19 CPU baselines; active registry artifact remains separate | New CPU model comparison; held-out evaluation and joblib load/inference check | Very high internal metrics, no patient IDs, feature timing and diagnosis proximity unresolved; research-only |
| Diabetes | UCI dataset 529 Phase 21 CPU logistic and forest runs on grouped feature profiles | New CPU comparison on the same Phase 21 grouped partitions; model selection and threshold used validation only | Survey label, no patient IDs, not prospective/lab-confirmed diabetes prediction |
| Heart | PTB-XL bounded patient-grouped ECG subset and Phase 21 CUDA run; legacy tabular heart artifact has a separate seven-field contract | Repeated the compact ECG fit on CUDA and strict-loaded the resulting checkpoint | ECG is a narrow abnormal-record task, not broad heart diagnosis; no new tabular Heart Disease cohort |
| Liver disease | UCI ILPD and Phase 19 CPU baselines | New CPU comparison after exact duplicate/conflicting-label screening; validation threshold selection | No patient IDs or external cohort; high false-negative concern and no clinical generalization |
| Lung / pneumonia | Pediatric 28×28 PneumoniaMNIST Phase 21 CUDA training and evaluation | Repeated the same bounded CUDA training and held-out screening procedure | No patient IDs; image hashing is not patient linkage; pediatric result is not adult/general lung evidence |
| Sepsis | Synthetic estimator only; no authorized outcome cohort | No clinical-cohort training | Blocked: patient time series, prediction time, observation window and outcome timing not established |
| Stroke risk | Synthetic estimator only; no longitudinal incident-outcome cohort | No clinical-cohort training | Blocked: controlled access and incident outcome/follow-up are absent |
| Kidney imaging | No KiTS23 or authorized ultrasound data; synthetic preprocessing only | Not acquired or trained | Blocked by acquisition/size/access review; tumor segmentation would not predict CKD |
| Liver imaging | No LiTS/MSD cohort; synthetic preprocessing only | Not acquired or trained | Blocked by size/access and cohort overlap review; segmentation is not general liver-disease classification |
| OCR | Phase 19 synthetic local OCR results; not part of this phase's retraining scope | Not rerun | Phase 19's synthetic-only measurements remain the last verified OCR evidence |

## Architecture and safety

The seven production registry entries, release manifest, endpoint contracts and clinical activation gates were left unchanged. Newly trained joblib/PyTorch artifacts remain offline. No research endpoint, production model registry entry, frontend source, patient data or live service was changed. Existing synthetic sepsis/stroke estimators remain demonstrations, not clinical evidence.

The Phase 21 authenticated workspace cleanup failure was traced to test cleanup deleting a patient whose foreign-key side effect would mutate an immutable access event. Phase 22 isolated that concurrency test in the existing disposable PostgreSQL schema fixture and removed the unnecessary patient-delete cleanup. The immutable audit behavior and schema migration were not weakened.

See the [seven-disease evaluation](PHASE22_SEVEN_DISEASE_TRAINING.md), [leakage assessment](PHASE22_LEAKAGE_AND_VALIDATION.md), [backend report](PHASE22_BACKEND_STABILITY.md), and [final report](PHASE22_FINAL_IMPLEMENTATION_REPORT.md).
