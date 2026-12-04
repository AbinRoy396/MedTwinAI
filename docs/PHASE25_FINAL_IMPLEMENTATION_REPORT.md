# Phase 25 final implementation report

Phase 25 trained two real-data research baselines. The public PhysioNet/CinC ICU subset supports retrospective classification of the already shifted hourly SepsisLabel through hour 48. NHANES supports classification of respondent-reported prior stroke. The future incident-stroke task is blocked by longitudinal data access. Neither artifact is an active clinical model.

| Task | Test unit and size | Accuracy | Balanced accuracy | Sensitivity | Specificity | Precision | F1 | AUROC | AUPRC |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| SepsisLabel | 12,615 hours from 360 release patients | .848 | .609 | .364 | .854 | .027 | .051 | .638 | .046 |
| Prior stroke status | 785 NHANES adults | .848 | .612 | .360 | .864 | .080 | .131 | .816 | .104 |
| Incident stroke | Unavailable | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A |

The models passed trusted checksum and fresh-process score replay. CPU model selection finished in 8.39 seconds total for sepsis and 2.39 seconds for stroke status. CUDA availability was independently measured on the RTX 4050 using PyTorch 2.12.0+cu132. No GPU training ran. The two datasets total 26,145,516 bytes including the PhysioNet licence copy. Their patient data, split manifests, replays and weights remain outside Git.

The strongest immediate research priority is a prospective pre-onset sepsis protocol using a larger authorized cohort, with prespecified alert burden, test-site separation, and calibration. For future stroke, first obtain institutional access to an appropriate longitudinal cohort. Stroke status may remain a didactic prevalence-classification example. The offline catalogue conveys these tasks and their availability. No new routes, clinical thresholds, migrations, frontend code, commits, pushes or deployments were introduced.

## File inventory

- Causal extractor `ai/phase25_sepsis.py`.
- Acquisition and experiments `scripts/phase25_fetch_sepsis.py`, `scripts/phase25_train_sepsis.py`, and `scripts/phase25_train_stroke_status.py`.
- Catalogue `ai/research_registry.py` and `ai/models/research_registry.json`.
- Tests `backend/tests/test_phase25_sepsis.py` and `backend/tests/test_phase24_research_registry.py`.
- Updates to `MASTER_IMPLEMENTATION_PROGRESS.md`, `MODEL_EVALUATION_MATRIX.md`, `DATASET_AND_GPU_PLAN.md`, and `FRONTEND_API_HANDOFF.md` under `docs/`.
- Phase 25 reports linked below.

## Phase reports

[Initial audit](PHASE25_INITIAL_AUDIT.md) · [Sepsis dataset](PHASE25_SEPSIS_DATASET_MANIFEST.md) · [Sepsis preprocessing](PHASE25_SEPSIS_PREPROCESSING.md) · [Sepsis training](PHASE25_SEPSIS_TRAINING_REPORT.md) · [Stroke dataset](PHASE25_STROKE_DATASET_MANIFEST.md) · [Stroke-status training](PHASE25_STROKE_STATUS_TRAINING.md) · [Future stroke](PHASE25_FUTURE_STROKE_RISK.md) · [Artifact checksums](PHASE25_MODEL_ARTIFACTS.md) · [Leakage controls](PHASE25_LEAKAGE_VALIDATION.md) · [Backend boundary](PHASE25_BACKEND_INTEGRATION.md) · [Test results](PHASE25_TEST_RESULTS.md)

The Phase 25 verification also corrected a Windows path comparison in `backend/tests/test_phase13_extraction.py`. This keeps the three existing OCR language-path assertions reproducible across operating systems.
