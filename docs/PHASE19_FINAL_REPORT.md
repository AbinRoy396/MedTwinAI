# Phase 19 final report: research training, datasets, and OCR

## Outcome

Phase 19 completed the feasible bounded CPU and synthetic-OCR work. Two compact research image models and four tabular baselines were fitted/evaluated, and real local Tesseract OCR was exercised on five synthetic documents and through the live correction/publication workflow. CUDA-enabled PyTorch, restricted cohorts, and real kidney/liver segmentation remain blocked or deferred. No new model was integrated into production inference; no clinical gate or frontend source was changed.

## GPU and environments

| Item | Verified result |
| --- | --- |
| GPU | NVIDIA GeForce RTX 4050 Laptop GPU, 6,141 MiB reported VRAM |
| Driver | 621.24; `nvidia-smi` advertises CUDA 13.5; CUDA Driver API reports 13.0 |
| Native driver probe | Passed: allocated, filled, read back, and freed 4 MiB |
| Research Python | Windows Python 3.12.10, isolated environment at `D:/MedTwinAI-phase19/venv` |
| PyTorch / torchvision | 2.7.1+cpu / 0.22.1+cpu |
| PyTorch CUDA | `torch.version.cuda is None`; `torch.cuda.is_available() == False`; no CUDA tensor operation succeeded |
| GPU model training | None; zero GPU hours and no training VRAM allocation |
| Disk | D: had 137,174,413,312 bytes free at initial check; approximately 133.3 GB after bounded work |

The attempted official CUDA wheel transfer was truncated and failed hash verification; it was rejected. The backend Python environment was not overwritten. Exact environment and commands are in [the GPU report](PHASE19_GPU_ENVIRONMENT.md).

## Dataset acquisition

All datasets and checkpoints are outside Git under `D:/MedTwinAI-phase19`. Total acquisition remained far below 5 GB; no dataset exceeded 2 GB.

| Dataset | Download/acquisition | License/access | Task and patient grouping |
| --- | ---: | --- | --- |
| UCI CKD | 45,092 bytes; SHA-256 `0eeea8d17f5ad8792d854999d6ddf1602ec4e116616f6ccdfdaef0ba8109e694` | CC BY 4.0 | 400 rows; no patient IDs or reliable feature/outcome timing |
| UCI ILPD | 23,817 bytes; SHA-256 `dbb065e6bf2b226b6d9c04f066ddc0b45173861dfb3a4df83f3710d3927ef5de` | CC BY 4.0 | 583 rows; no patient IDs |
| PneumoniaMNIST | 4,170,669 bytes; SHA-256 `e1792d3f03751cb101e99f19a63b3c1941436c988665f47853417b05be250cd8` | CC BY 4.0 | Pediatric 28x28 classification; official image splits, no patient IDs |
| PTB-XL 1.0.3 subset | 20,203,314 source bytes across 435 files; derived SHA-256 `93807d9db86faa9b4f41339f02913f57f951bf69570e966522b9276cd65ed610` | CC BY 4.0 | 216 unique patients, one selected record each; official fold separation, 128/40/48 train/validation/test |

No diabetes data were downloaded because exact OpenML 37 reuse terms remain unresolved. No restricted or >2 GB dataset was acquired. Sepsis needs an approved time-indexed cohort and endpoint; stroke requires controlled longitudinal incident-outcome access. KiTS23, LiTS/MSD and other organ-imaging sources require additional access/terms, deduplication, or resource review. See the [complete manifest](PHASE19_DATASET_MANIFEST.md).

## Seven-category evaluation

These are retrospective research measurements, not clinical validation. For new fits, random seed was 1907. The test partitions were not used for tuning. AUROC and average precision (AP) are reported where measurable.

| Category | New Phase 19 result | Evaluation/status and unresolved blocker |
| --- | --- | --- |
| CKD | Age/BP: test sensitivity .552, specificity .929, AUROC .788, AP .906; missingness-only: sensitivity .586, specificity .929, AUROC .836, AP .907 | 96/32/43 split after exact-row/label-conflict controls; small reduced cohort, no patient grouping, timing/leakage unresolved. Historical .990 accuracy is not promoted; missingness-only discrimination reinforces concern. |
| Diabetes | No new fit | Exact dataset reuse terms unresolved; historical 71.9% accuracy is not newly reproduced. |
| Heart | PTB-XL ECG: test n=48; accuracy .708, sensitivity .583, specificity .833, F1 .667, AUROC .781, AP .782, Brier .227; confusion TN/FP/FN/TP 20/4/10/14 | Official patient-grouped folds; balanced 216-patient subset. This is a binary ECG label task, not diagnosis of all heart disease. Existing seven-feature artifact vs thirteen-feature legacy contract remains explicitly isolated. |
| Liver | ILPD logistic: sensitivity .755, specificity .634, AUROC .786, AP .897; forest: sensitivity .814, specificity .439, AUROC .725, AP .879 | 320/107/143 split; patient IDs unavailable. Historical artifact missed 43/102 positives. |
| Lung | Filtered pediatric CXR test n=449; accuracy .835, sensitivity .966, specificity .645, F1 .874, AUROC .914, AP .904, Brier .131; confusion 118/65/9/257 | Compact 28x28 experiment, no patient IDs. A near-duplicate hash screen removed 175 test images but does not prove independence. Not adult performance. |
| Sepsis | No new cohort model; synthetic estimator retained | No evaluated clinical cohort; temporal prediction time, observation window and label timing unresolved. |
| Stroke | No new cohort model; synthetic estimator retained | No evaluated longitudinal cohort; cross-sectional classification cannot establish future risk. |

CKD/ILPD baselines and full metrics are in the [seven-model report](PHASE19_SEVEN_MODEL_EVALUATION.md). Historical model values are summarized in the [evaluation matrix](MODEL_EVALUATION_MATRIX.md).

## Imaging experiments

| Area | Status | Details |
| --- | --- | --- |
| Lung | **Trained and evaluated** | Pediatric PneumoniaMNIST compact 2D CNN; CPU, eight epochs, seed 1907; latest checkpoint SHA-256 `a1e08a41aee3772e891cd02763fd60a840ec209acea92f38865cfe399b85eebd`. |
| Heart | **Trained and evaluated** | PTB-XL v1.0.3 compact 1D ECG CNN; CPU, eight epochs, seed 1907; latest checkpoint SHA-256 `179c820d2ac39735f488c1037c9bde9e464370cead3136105e234d59340a08a8`. |
| Kidney | **Prepared but not trained** | Synthetic CT transforms and shape/metric checks only. No KiTS23 data; no claim about CKD. |
| Liver | **Prepared but not trained** | Synthetic CT transforms and shape/metric checks only. No LiTS/MSD data; no claim about general liver disease. |
| Echo, cardiac CT/MRI, kidney/liver ultrasound | **Not attempted** | No approved task/dataset selected within this bounded run. |

The latest measured fit/evaluation durations were 0.50 s for ECG and 10.46 s for CXR on CPU; these do not include all setup and do not represent deployment throughput. Repeat runs with the same seed had tensor-by-tensor identical model state dictionaries, although serialized checkpoint hashes differed. See [four-organ imaging report](PHASE19_FOUR_ORGAN_IMAGING.md).

## OCR

WSL Ubuntu 22.04.5, isolated CPython 3.12.10, Pillow 12.2.0, pypdf 7.2.0, and tesserocr 2.9.2 were used locally through the application sandbox. The tesserocr wheel reports bundled Tesseract 5.5.1; the system command reports Tesseract 4.1.1. Five synthetic fixtures were tested (JPEG, EXIF-rotated JPEG, low-contrast PNG, scanned PDF, blank PNG). Four text fixtures had 0 character edits in 188 reference characters and 0 word edits in 26 reference words. Six of six expected lab fields matched; synthetic-fixture precision/recall were 1.00 for this exact set. Unknown Ferritin was preserved, missing Sodium unit/date stayed unknown, and the blank image returned `unsupported_scan`.

The live OCR/PostgreSQL test passed (**1 passed**) on a disposable loopback-only PostgreSQL 16.16 WSL cluster. It verified required clinician correction before lab publication and no publication, medication-course change, or Digital Twin change for the prescription candidate. The WSL system Python 3.10.12 remains unsuitable for this code, but an isolated stable 3.12.10 runtime is now in place. OCR candidates remain review-required and unverified until the workflow records clinician review/publication. Full detail is in the [OCR report](PHASE19_OCR_VERIFICATION.md).

## Endpoints, safety, and regression

- **New Phase 19 research endpoints integrated:** none. New tabular, ECG, CXR and segmentation experiments remain offline artifacts outside Git.
- The existing isolated seven-feature heart endpoint and its required-input/error behavior were preserved. The legacy thirteen-feature schema was not padded or silently changed.
- No production inference gate was enabled, no unreviewed OCR result was published, and no synthetic output was represented as a real clinical prediction.
- No frontend source was modified.

| Verification | Result |
| --- | --- |
| Full backend + Digital Twin regression, disposable PostgreSQL 16 | 430 passed, 0 failed, 16 skipped, 39 warnings |
| Full WSL backend + Digital Twin regression, disposable PostgreSQL 16 | 430 passed, 0 failed, 15 skipped, 893 warnings |
| Authenticated PostgreSQL workspace tests | 7 passed, 0 failed, 23 warnings |
| Windows document/OCR-targeted tests | 24 passed, 5 skipped, 2 warnings |
| Phase 19 research tests in isolated ML environment | 5 passed, 1 skipped (optional CUDA) |
| Opt-in WSL sandbox/document/OCR integration tests | 6 passed, 0 failed, 6 warnings |
| Focused Tesseract data-path tests | 3 passed, 10 deselected, 2 warnings |
| Non-root Linux storage/resource probe | 5 passed |
| Synthetic OCR application harness | 5 fixture files processed; measured results above |

The Phase 18 report's historical 41-pass non-root WSL result is retained as historical evidence only. The new WSL counts above are separately measured in Phase 19. The local WSL PostgreSQL test cluster and the Windows Phase 19 test cluster were stopped after verification.

## Files and follow-up

Phase 19 documentation: [GPU environment](PHASE19_GPU_ENVIRONMENT.md), [dataset manifest](PHASE19_DATASET_MANIFEST.md), [seven-model evaluation](PHASE19_SEVEN_MODEL_EVALUATION.md), [four-organ imaging](PHASE19_FOUR_ORGAN_IMAGING.md), [OCR verification](PHASE19_OCR_VERIFICATION.md), [evaluation matrix](MODEL_EVALUATION_MATRIX.md), [dataset/GPU plan](DATASET_AND_GPU_PLAN.md), [frontend handoff](FRONTEND_API_HANDOFF.md), and [master progress](MASTER_IMPLEMENTATION_PROGRESS.md).

The implementation work includes the bounded acquisition/training/OCR scripts under `scripts/phase19_*.py`, the Phase 19 research tests, Bubblewrap compatibility handling in `ai/ehr/document_sandbox.py`, installed Tesseract data-path discovery in `ai/ehr/_document_worker.py`, and sandbox/OCR coverage in the related backend tests. No data or model weights were committed.

Before presentation, show measured research-only CPU results with the dataset limitations visible; label CKD missingness and pediatric CXR patient-independence concerns; distinguish ECG classification from general heart diagnosis; identify segmentation as prepared-only; and show OCR candidates as requiring clinician review. Remaining technical work is to install and verify a complete hash-checked CUDA-enabled PyTorch runtime in the isolated environment. Additional downloads/training involving restricted, uncertain, or >2 GB datasets require explicit authorization and confirmed terms. No commit, push, merge, or deployment was performed.
