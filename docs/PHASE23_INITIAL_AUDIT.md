# Phase 23 initial audit

## Scope and evidence

Phase 23 rechecked the Phase 22 external run records and checkpoints, the active model registry/release manifest, the current Windows CUDA environment, local OCR behavior, the active FastAPI OpenAPI surface, and the PostgreSQL-backed synthetic workflow. It did not download datasets, fit or tune models, alter model artifacts, change production inference behavior, edit frontend source, or use real patient data.

The Phase 22 state was present at `D:\MedTwinAI-phase22`; all five checkpoint hashes matched the corresponding run logs. The original source datasets remained outside Git at `D:\MedTwinAI-phase19\data` and `D:\MedTwinAI-phase21\data`. Phase 23 audit outputs are stored outside the repository at `D:\MedTwinAI-phase23\metrics`.

## Observed baseline

- The isolated Windows ML environment is `D:\MedTwinAI-phase21\venv`, Python 3.12.10, PyTorch 2.12.0+cu132, CUDA runtime 13.2. `torch.cuda.is_available()` was `True`; a CUDA tensor sum returned 120 and allocated memory returned to 0 after tensor cleanup.
- The GPU is an NVIDIA GeForce RTX 4050 Laptop GPU, driver 621.24, 6,141 MiB VRAM. A contemporaneous `nvidia-smi` sample showed 1,838 MiB used, 2% utilization and 47.2 C. D: had 120 GiB free.
- The active registry contains seven release entries; none references a Phase 22 artifact. Phase 22 artifacts remain external and are not production releases.
- `MEDTWIN_DOCUMENT_API` was unset, so document and related isolated integration routers were absent from the loaded app's OpenAPI. The current schema contains 77 paths and 83 operations.
- WSL local OCR dependencies were present: Pillow 12.2.0, pypdf 7.2.0, tesserocr with Tesseract 5.5.1.
- The worktree already contained extensive changes from prior phases. Phase 23 additions were limited to `scripts/phase23_ocr.py`, `scripts/phase23_api_contract_audit.py`, `scripts/phase23_validate_artifacts.py`, Phase 23 documentation, and the requested updates to existing progress/matrix/plan/handoff documents.

## Training and acquisition decision

Phase 22's measured runs were verified by loading their saved estimators and replaying the recorded holdouts; no Phase 23 retraining was needed to answer the verification objective. Dataset terms and access candidates are recorded in [the Phase 23 dataset manifest](PHASE23_DATASET_MANIFEST.md). No new dataset download or approval request was made in Phase 23.

## Remaining uncertainties

The high CKD score remains suspicious because patient identifiers and feature timing are unavailable. UCI 529 groups repeated feature profiles but cannot establish patient independence. The heart and lung imaging estimates are narrow benchmarks. Sepsis, future stroke, kidney segmentation and liver segmentation remain without evaluated real cohorts. The backend still exposes legacy prediction routes; Phase 23 did not enable the Phase 22 artifacts on those routes or change any activation gate.
