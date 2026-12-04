# Phase 29 initial audit

## Repository state

- Repository root: `D:\New folder\MedTwinAI`.
- Backend entry point: `backend/app/main.py`; the authenticated FastAPI app registers the workspace and patient
  access routes by default. Document routes, composed document workflow, and the research catalogue are conditional
  on explicit environment flags.
- PostgreSQL migrations are applied by `backend/app/migrate.py` / `app.postgres_store.migrate()`.
- Runtime grant logic and the explicit-target CLI are in `backend/app/clinical_grants.py`.
- Session authentication, role checks, origin checks, and patient scoping are in `backend/app/workspace.py`.
- The isolated document workflow and its required non-root POSIX/PostgreSQL/storage checks are in
  `backend/app/local_document_workflow.py`.
- DICOM category/modality enforcement is in `backend/app/medical_file_validation.py` and is called during
  `MedicalFileService` ingestion. The current documented mismatch response is 422
  `modality_category_mismatch`.

## Existing state and report reconciliation

The worktree was already broadly modified and had many untracked files before Phase 29. Existing unrelated changes
were preserved. No Phase 29 source changes had been made at this initial audit.

The actual Phase 28 report names differ from several requested names in the Phase 29 prompt:

- `PHASE28_LOOPBACK_TLS.md` (requested `PHASE28_TLS_CLEANUP.md`)
- `PHASE28_FRONTEND_HANDOFF.md` (requested `PHASE28_FRONTEND_API_HANDOFF.md`)
- `PHASE28_BACKEND_END_TO_END.md` (requested `PHASE28_BACKEND_END_TO_END_REPORT.md`)
- `PHASE28_SECURITY_TESTS.md` (requested `PHASE28_SECURITY_TEST_RESULTS.md`)
- The other requested Phase 28 reports exist with the expected names.

All 17 existing Phase 28 reports were read. The Phase 28 default OpenAPI snapshot exists at
`D:\MedTwinAI-phase28\metrics\phase28_openapi_default.json`; SHA-256 verified as
`601F34F185A23EB7301D9112D338AC3615F04FC0033EF58076E2716B7711F9B5`, length 261,556 bytes. The snapshot reports
77 paths / 83 operations with the existing session-cookie security scheme.

## Environment and artifacts

- Host development environment: Windows 11 working tree, with Ubuntu 22.04.5 LTS WSL available.
- WSL test interpreter: `/usr/local/share/medtwinai-phase19-ocr312/bin/python`, Python 3.12.10.
- System WSL interpreter: Python 3.10.12; not used for the suite.
- PostgreSQL: 16.16. A new named disposable cluster was created on loopback port 55461 for Phase 29.
- Tesseract: `/usr/bin/tesseract`, 4.1.1, available for local synthetic OCR.
- Existing Windows research environment: `D:\MedTwinAI-phase21\venv\Scripts\python.exe`, Python 3.12.10,
  PyTorch 2.12.0+cu132; CUDA was available during prior Phase 28 verification.
- Existing offline artifacts were found under `D:\MedTwinAI-phase22\artifacts` and
  `D:\MedTwinAI-phase25\artifacts`; no Phase 29 training or artifact modification is authorized.

## Confirmed workflow and constraints

The default app omits document, medical-file, evidence, association, and clinician-report routes unless the isolated
document workflow is explicitly configured. That profile requires secure authentication, non-root POSIX, PostgreSQL,
one dedicated schema, separate least-privilege runtime logins, file-backed distinct keys, private storage, and the
synthetic-only opt-in flag. Publication additionally requires the publisher login and flag. Research catalogue
metadata has its own opt-in flag; inference requires additional explicit trust flags and remains research-only.

Existing tests provide focused component and route-composition coverage. Phase 29 must not equate that evidence with
a live configured-app journey. The actual configured app integration, current project-wide dirty state, external
artifact availability, TLS state outside the named profile, and any production readiness remain separate concerns.

## Initial disposition

The Phase 28 backend baseline is reproducible in the named disposable environment. The main Phase 29 acceptance
risks are establishing the configured app journey with real isolated database roles, proving clean/existing grant
reproducibility, reviewing actual OpenAPI diffs, and making frontend examples accurately reflect flags and errors.
No frontend edits, real patient data, dataset downloads, training, clinical activation, commits, or deployment are
planned.
