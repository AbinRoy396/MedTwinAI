# Phase 27 final implementation report

Phase 27 verified a connected, synthetic clinician-to-researcher workflow in real Chromium on trusted loopback HTTPS with a non-root WSL FastAPI process and PostgreSQL 16.13. Sign-in, patient navigation and sign-out were exercised in the existing interface. Document processing, publication, imaging association, medication history, the longitudinal evidence report and the model catalogue used credentialed browser Fetch because the frontend has no corresponding screens. Full UI-driven E2E remains blocked on teammate integration.

## Changes

- `backend/app/clinical_grants.py` — the workspace can read the minimum patient ownership column required for administrator checks and patient listing. Existing installations of this isolated profile need to reapply the grants. No migration is required.
- `backend/app/medication_evidence.py` and `backend/app/medication_reconciliation.py` — clinician-authored medication observations appear in reconciled evidence with dates, author and correction lineage. They do not create or modify courses. Historical observations stay historical, and records without stable course identity remain outside the confirmed active list.
- `backend/tests/test_phase9_roles.py` and `backend/tests/test_phase18_master_workflow.py` — extended coverage for column-level permissions, observation provenance, historical status and correction without course activation.
- `docs/FRONTEND_API_HANDOFF.md` and `docs/MASTER_IMPLEMENTATION_PROGRESS.md` — Phase 27 cross-references.

## Verification

| Run | Passed | Failed | Skipped | Warnings | Duration |
| --- | ---: | ---: | ---: | ---: | ---: |
| Windows baseline backend, PostgreSQL fixtures and Digital Twin | 453 | 0 | 24 | 40 | 149.83 s |
| Windows final backend, PostgreSQL fixtures and Digital Twin | 453 | 0 | 24 | 40 | 141.67 s |
| Authenticated Windows PostgreSQL workspace | 7 | 0 | 0 | 24 | 12.29 s |
| Non-root WSL OCR integration selection | 2 | 0 | 0 | 3 | 8.28 s |
| Detached research HTTP integration selection | 2 | 0 | 0 | 3 | 5.27 s |
| Offline frozen checkpoint synthetic replay | 7 | 0 | 0 | 0 reported | Not timed |
| Frontend TypeScript check, isolated copy | Exit 0 | — | — | 0 reported | Not timed |
| Playwright connected workflow and separate negative run | 2 | 0 | 0 | 0 reported | Not timed |

The WSL test selection deselected ten cases and the detached HTTP selection deselected nine. Windows skips covered the opt-in Linux deployment/worker profile, POSIX features, authenticated workspace mode and optional artifact tests. The authenticated workspace, OCR and checkpoint checks were exercised separately as shown. The pre-existing legacy Playwright specs were not run as part of this profile. See the [browser report](PHASE27_BROWSER_END_TO_END_REPORT.md) and [security results](PHASE27_SECURITY_TEST_RESULTS.md).

The live catalogue reported seven checksum-verified artifacts and no available scoring. All seven reproduced their frozen synthetic scores offline, including the existing Torch ECG and CXR fixtures. The checks did not repeat held-out dataset evaluations. Future stroke-risk remains unavailable. The sepsis hourly benchmark remains research only, with no clinical alerting. Legacy synthetic/benchmark routes remain present and outside the Phase 27 demonstration. No clinical prediction capability was activated.

## Remaining work and restrictions

This remains an academic research prototype. Follow the [frontend teammate handoff](PHASE27_FRONTEND_INTEGRATION_HANDOFF.md) to add actual clinician and research screens, then repeat this journey using UI controls only. Define stable response schemas for consolidated evidence before generating frontend types. Continue to require verified access controls, retention and storage, and deployment-specific worker/container isolation before considering broader activation. This local run used private filesystem storage in an isolated profile. It did not verify encryption at rest, production certificate issuance or renewal, or production readiness.

The browser tested a valid OCR run, wrong-signature upload, duplicate upload, stale review, malformed medication fields and cross-patient denials. The wider Windows regression covers additional parser, idempotency, conflict and transaction cases. Missing OCR runtime and deployment failures were not induced in the live browser profile. The current frontend v2 export is unavailable. A second backend process verified persistent reads while the first remained running.

The DICOM upload accepted a caller label of `chest_xray` for a fixture whose parsed modality was `CT`. The projection preserved the actual CT value. Category enforcement requires an agreed compatibility policy for existing records. See the [imaging association findings](PHASE27_IMAGING_ASSOCIATION.md).

## Phase 27 documents

[Initial audit](PHASE27_INITIAL_AUDIT.md) · [Loopback TLS](PHASE27_LOOPBACK_TLS.md) · [Frontend contract audit](PHASE27_FRONTEND_CONTRACT_AUDIT.md) · [Browser authentication](PHASE27_BROWSER_AUTHENTICATION.md) · [Patient workflow](PHASE27_PATIENT_WORKFLOW.md) · [Documents](PHASE27_DOCUMENT_WORKFLOW.md) · [Imaging association](PHASE27_IMAGING_ASSOCIATION.md) · [Digital Twin](PHASE27_DIGITAL_TWIN_WORKFLOW.md) · [Medication](PHASE27_MEDICATION_WORKFLOW.md) · [Clinician report](PHASE27_CLINICIAN_REPORT_WORKFLOW.md) · [Research models](PHASE27_RESEARCH_MODEL_VERIFICATION.md) · [Browser E2E](PHASE27_BROWSER_END_TO_END_REPORT.md) · [Teammate handoff](PHASE27_FRONTEND_INTEGRATION_HANDOFF.md) · [Security](PHASE27_SECURITY_TEST_RESULTS.md) · [Final implementation report](PHASE27_FINAL_IMPLEMENTATION_REPORT.md).
