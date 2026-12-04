# Phase 28 initial audit

## Scope and guardrails

Phase 28 verified backend/API behavior, DICOM category/modality consistency, PostgreSQL runtime grants, and the
existing synthetic workflows. It did not modify frontend source, retrain models, change thresholds, activate
clinical inference, access real patient records, or apply grants to a non-disposable database.

The worktree already contained changes from earlier phases. They were preserved. Current source inspection showed
that DICOM category/modality validation was already implemented in `medical_file_validation.py` and called before
file persistence. The Phase 27 report and fixtures were stale: they still described a synthetic CT DICOM file
labelled `chest_xray`, a mismatch that the current service rejects. One fixture omitted the required modality.
The tests and fixtures were corrected to assert the current contract rather than weaken it.

## Environment and baseline

- Disposable database: PostgreSQL 16.16, database `medtwin_phase28`, loopback port 55460.
- Test interpreter: `/usr/local/share/medtwinai-phase19-ocr312/bin/python`, Python 3.12.10 in WSL.
- Pre-change backend baseline: 451 passed, 3 failed, 23 skipped, 2,536 warnings in 215.74 seconds.
- All three baseline failures were stale DICOM fixture expectations. They did not demonstrate a runtime regression.
- Post-change backend suite: 456 passed, 0 failed, 23 skipped, 2,536 warnings in 205.29 seconds.

The focused DICOM, scan-association, integrated-workflow, and grant tests passed 25/25 before the full run.
Authenticated workspace tests separately passed 4/4 against the disposable PostgreSQL database. The OCR integration
test separately passed 1/1 using synthetic material and local Tesseract 4.1.1.

## Research-artifact and API checks

The seven frozen research artifacts remained outside Git. Their synthetic checkpoint scores were replayed with the
existing Torch-enabled Windows ML environment; all seven matched their frozen values within the test tolerance.
The first WSL replay attempt could not load the ECG and CXR artifacts because that isolated WSL interpreter has no
Torch installed. The successful direct replay used the already-installed `D:\MedTwinAI-phase21\venv` environment
(PyTorch 2.12.0+cu132; CUDA available). This was inference compatibility verification only, not a training run or
held-out evaluation.

The generated authenticated default-app OpenAPI snapshot contains 77 paths and 83 operations and declares the
existing `WorkspaceSessionCookie` scheme. The snapshot is outside Git at
`D:\MedTwinAI-phase28\metrics\phase28_openapi_default.json`. Feature-gated workflow routes are not implied to be
available merely because their builders exist in source.

## Verification boundary

The full regression and targeted integrations use only synthetic fixtures in the named disposable database. TLS
cleanup checks inspected the Phase 27 disposable profile and local trust stores; they did not alter trust stores.
No datasets were downloaded and no model was trained in Phase 28. See the [final report](PHASE28_FINAL_REPORT.md)
for the exact changed files and per-area outcomes.
