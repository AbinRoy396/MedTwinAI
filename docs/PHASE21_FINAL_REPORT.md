# Phase 21 final report

## Outcome

Phase 21 verified a working isolated CUDA PyTorch environment on the RTX 4050, acquired one small CC BY 4.0 dataset, trained CPU tabular baselines and sequential GPU ECG/CXR experiments, verified artifact loading, and ran backend regression with disposable PostgreSQL fixtures. CKD and liver Phase 19 results were not retrained. Sepsis, longitudinal stroke, kidney segmentation and liver segmentation remain blocked. No model was added to clinical inference, no production gate was enabled, no frontend source was modified, and no commit or deployment was made.

## GPU and environment

RTX 4050 Laptop GPU, 6,141 MiB; driver 621.24; PyTorch 2.12.0+cu132 / CUDA runtime 13.2; Python 3.12.10. `torch.cuda.is_available()` returned `True`, a 1,024×1,024 CUDA matrix operation completed, peak allocation was 21,102,592 bytes, and user allocations returned to the warmed CUDA-library baseline after cleanup. CPU fallback was also exercised. Exact setup and limits are in [GPU environment](PHASE21_GPU_ENVIRONMENT.md).

## Dataset and model summary

| Category | Downloaded | Trained | Evaluated | Ready | Blocked |
|---|---|---|---|---|---|
| CKD | Yes, reused Phase 19 UCI CKD | Phase 19 CPU only; no Phase 21 fit | Yes, prior Phase 19 held-out results | Offline artifacts load; not clinically ready | Missing patient IDs and feature/diagnosis timing; leakage concerns |
| Diabetes | Yes, UCI dataset 529 | Yes, Phase 21 CPU logistic and forest | Yes, grouped held-out test | Offline joblibs load; not clinically ready | Symptom-survey label and no patient IDs |
| Heart | Yes, reused PTB-XL subset | Yes, Phase 21 RTX 4050 ECG | Yes, patient-grouped subset test | Offline checkpoint loads; not clinically ready | Narrow binary ECG task; legacy heart feature-contract mismatch |
| Liver disease | Yes, reused Phase 19 UCI ILPD | Phase 19 CPU only; no Phase 21 fit | Yes, prior Phase 19 held-out results | Offline artifacts load; not clinically ready | No patient IDs; false-negative and source limitations |
| Lung / pneumonia | Yes, reused Phase 19 PneumoniaMNIST | Yes, Phase 21 RTX 4050 CXR | Yes, filtered held-out pediatric test | Offline checkpoint loads; not clinically ready | No patient IDs; pediatric 28×28 scope and similarity-screen limits |
| Sepsis | No | No cohort model; synthetic estimator retained | No clinical-cohort evaluation | No; demo estimator only | No authorized, temporally labeled patient cohort |
| Stroke risk | No | No cohort model; synthetic estimator retained | No prospective risk evaluation | No; demo estimator only | No approved longitudinal incident-outcome cohort |

“Ready” means only that the offline research artifact can load and satisfy its software contract. **None of these models is ready for clinical use or production inference.**

| Category | Data | Phase 21 training | Held-out accuracy / AUROC / AUPRC | Research artifact |
|---|---|---|---|---|
| CKD | Existing UCI CKD, reused from Phase 19 | No new fit; prior CPU experiments only | Prior age/BP .674 / .788 / .906; missingness-only .698 / .836 / .907 | Existing offline Phase 19 checkpoints load-checked. Leakage and patient-independence blockers remain. |
| Diabetes | UCI Early Stage Diabetes 529; 520 rows; CC BY 4.0; 34,682 bytes; SHA-256 in manifest | Logistic regression and random forest, CPU; grouped split by identical feature vector | Logistic .819 / .913 / .956; forest .924 / .963 / .983 | Both Phase 21 joblibs saved and reloaded. Symptom-survey labels are not prospective clinical outcomes. |
| Heart | Existing PTB-XL 1.0.3 subset, reused | Binary ECG CNN on RTX 4050, 8 epochs | .688 / .783 / .784, n=48 | State dict strict-load verified. ECG task is not general heart-disease diagnosis. |
| Liver | Existing UCI ILPD, reused from Phase 19 | No new fit; prior CPU experiments only | Prior logistic .720 / .786 / .897; forest .706 / .725 / .879 | Existing offline Phase 19 checkpoints load-checked. No patient IDs; false-negative and source limitations remain. |
| Lung | Existing pediatric PneumoniaMNIST, reused | 28×28 CXR CNN on RTX 4050, 8 epochs | .835 / .914 / .903, filtered n=449 | State dict strict-load verified. Pediatric and no-patient-ID limitations remain. |
| Sepsis | No approved outcome cohort downloaded | No fit; synthetic estimator remains software demo only | Not available | No research model artifact based on an evaluated clinical cohort. |
| Stroke risk | No approved longitudinal cohort downloaded | No fit; synthetic estimator remains software demo only | Not available | No future-risk model artifact. |

Full metrics, false-negative counts, split information and hashes are in [seven-model evaluation](PHASE21_SEVEN_MODEL_EVALUATION.md). Kidney and liver imaging have no real-dataset segmentation metrics; details are in [four-organ imaging](PHASE21_FOUR_ORGAN_IMAGING.md).

## OCR and integration

OCR was **not rerun in Phase 21**. Phase 19 measured local OCR on five synthetic fixtures: four text-bearing fixtures had 0 character edits across 188 reference characters and 0 word edits across 26 reference words; 6/6 expected laboratory fields matched. The disposable PostgreSQL correction/publication OCR test passed 1 test at that time. Those Phase 19 measurements remain synthetic-only and are not new Phase 21 results. No Phase 21 research endpoint or frontend contract was added. All model outputs remain offline; no unreviewed OCR result or synthetic prediction was published.

## Validation

| Validation | Actual result |
|---|---|
| Focused Phase 19 + Phase 21 research tests in isolated ML environment (`--noconftest`) | 8 passed in 7.56 s |
| Full WSL backend suite, non-root, disposable PostgreSQL 16 fixtures enabled | 434 passed, 0 failed, 15 skipped, 2,519 warnings in 194.07 s |
| Phase 20 patient-owned access tests, isolated PostgreSQL 16 | 2 passed, 0 failed, 179 warnings |
| Additional authenticated `test_workspace.py` run | 2 passed, 1 failed, 2 skipped. The failure is `test_concurrent_postgres_writers_preserve_independent_timeline_changes`: cleanup deletes a patient whose immutable Phase 20 access-event record blocks the FK-driven patient-id update. No Phase 20 behavior or test was changed as part of Phase 21. |
| Pylance diagnostics / Python syntax for the new Phase 21 script and tests | No diagnostics; no syntax errors |
| `git diff --check` | Reports pre-existing trailing whitespace in `backend/tests/conftest.py` and working-copy CRLF notices; that file was not changed for Phase 21. |

The isolated PostgreSQL cluster listened only on `127.0.0.1:55449`, ran as the non-root WSL user, and was stopped and removed after testing. No shared or production database was accessed.

## Files and remaining work

Created or updated for Phase 21:

- `scripts/phase21_diabetes.py`
- `backend/tests/test_phase21_research.py`
- `docs/PHASE21_DATASET_MANIFEST.md`
- `docs/PHASE21_GPU_ENVIRONMENT.md`
- `docs/PHASE21_SEVEN_MODEL_EVALUATION.md`
- `docs/PHASE21_FOUR_ORGAN_IMAGING.md`
- `docs/PHASE21_FINAL_REPORT.md`
- `docs/MASTER_IMPLEMENTATION_PROGRESS.md`
- `docs/MODEL_EVALUATION_MATRIX.md`
- `docs/DATASET_AND_GPU_PLAN.md`
- `docs/FRONTEND_API_HANDOFF.md`
- `scripts/phase19_imaging.py` remains behaviorally unchanged after a reverted deterministic-mode experiment.

Before presentation, show the pediatric CXR and narrow ECG tasks with population and split limitations visible; distinguish the UCI symptom-survey benchmark from clinical diabetes prediction; present CKD missingness and liver false-negative concerns; label sepsis/stroke as unvalidated synthetic demos; and show kidney/liver segmentation as blocked. Further data acquisition needs confirmed license/access, patient grouping and size compliance. No additional downloads or compute approval were sought or bypassed.
