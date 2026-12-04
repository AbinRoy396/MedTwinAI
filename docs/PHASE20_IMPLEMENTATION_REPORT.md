# Phase 20 implementation report: patient-owned profiles and consent-based clinician access

## Result

Phase 20 adds patient-owned profiles and a patient-approved, scope-limited access path for newly registered doctors. The implementation is additive to the existing clinician-reviewer assignment workflow. It was exercised with synthetic accounts against disposable PostgreSQL 16 schemas. No frontend source, deployment configuration, or clinical production inference gate was changed.

## Implemented

- Migration `012_patient_owned_access.sql` adds the patient/doctor roles, immutable ownership links for new patient profiles, doctor verification status, access requests and time-limited grants, sharing challenges, access events, and notification outbox/preferences/receipts.
- Patient registration creates an empty owned chart without inventing age or other demographic values. It does not match or claim legacy patient rows.
- Doctor registration begins in `pending` state. An administrator may set `verified`, `suspended`, or `rejected` and optionally record a reference.
- Verified doctors may request explicit scopes using a patient public UUID or a five-minute, single-use sharing challenge. A patient may deny or approve a subset of requested scopes. Grants expire after 90 days and can be revoked.
- Shared workspace authorization and PostgreSQL patient-scoped transactions recheck patient ownership or the current verified-doctor grant. Admin access/assignment to patient-owned charts is denied, and existing patient lists exclude owned profiles from the admin view.
- The doctor access-request listing returns a public UUID, not the internal patient identifier, before the patient approves a grant. Internal patient identifiers are available through the doctor grant listing only after consent.
- `PATCH /v2/me/profile` changes only the display name. Tests verify the update preserves the patient-reported medical-history event and its provenance.
- Patient reports remain `patient_reported`; patient accounts cannot create clinician-authored medical-history entries or medication events. Scope mapping distinguishes medication-context reads, saved-check writes, and medication-course changes.
- Access events are append-only and omit clinical payloads. In-app notifications are stored in the database; no external dispatcher or retry worker is implemented.

The route contracts and frontend-facing response shapes are in the [access/notification API detail](PHASE20_ACCESS_NOTIFICATIONS.md) and [frontend handoff](FRONTEND_API_HANDOFF.md). The design boundaries are in the [architecture note](PHASE20_PATIENT_OWNED_ARCHITECTURE.md).

## Validation

| Validation | Actual result |
| --- | --- |
| Phase 20 access and migration tests | **7 passed**, 0 failed, 179 warnings, 10.84 seconds |
| Full backend suite (`pytest backend/tests -q`) | **432 passed**, 0 failed, **15 skipped**, 893 warnings, 172.21 seconds |
| Pylance diagnostics | No diagnostics in the changed Phase 20 access module or acceptance test after final edits |
| Python syntax check | No syntax errors in the Phase 20 access module or tests |
| `git diff --check` | Exit code 0; Git emitted only existing LF-to-CRLF working-copy notices for `main.py` and `postgres_store.py` |

Tests ran in WSL Ubuntu 22.04 with the existing isolated CPython 3.12.10 environment and a temporary PostgreSQL 16.16 cluster listening only on `127.0.0.1`. The Phase 20 fixtures created and removed isolated schemas. The temporary cluster was stopped and removed after validation. No real patient records were used. The full-suite skip count is reported as observed; skipped tests were not counted as passes.

## Routes added

- Registration: `POST /auth/register/patient`, `POST /auth/register/doctor`.
- Patient profile: `GET /v2/me/profile`, `PATCH /v2/me/profile`.
- Doctor status and administrative verification: `GET /v2/doctors/me/status`, `PUT /v2/admin/doctors/{doctor_username}/verification`.
- Consent: `POST /v2/me/sharing-challenges`, `POST /v2/doctors/access-requests`, `GET /v2/me/access-requests`, `GET /v2/doctors/access-requests`, `POST /v2/me/access-requests/{request_id}/decision`, patient/doctor grant lists, and patient grant revocation.
- Access transparency: `GET /v2/me/access-events`, notification preferences, in-app notifications, and notification-read receipt.

All new routes require authenticated PostgreSQL mode. Session cookies remain HTTP-only and secure according to the existing workspace configuration. Authentication, role, origin, scope, patient ownership, and current grant checks remain server-side.

## Limitations and production blockers

- Doctor verification is administrator-controlled state, not independent credential verification. Do not equate `verified` with an external credential check.
- Existing legacy charts remain unowned. There is no identity-proofing or ownership-claim workflow.
- Public registration has no verified email/phone, MFA, or account-recovery flow. Do not enable a public production signup workflow without a separate threat/privacy review and operational controls.
- There is no delegated guardian/representative access, external notification delivery, retry worker, or delivery receipt.
- Frontend implementation is intentionally absent. Review the handoff contract and consent UX before mounting the routes in a patient/doctor interface.
- No production deployment, migration rollout, commit, push, merge, or clinical gate activation occurred.

## Files created or modified for Phase 20

Created:

- `backend/app/patient_access.py`
- `backend/migrations/012_patient_owned_access.sql`
- `backend/tests/test_phase20_patient_access.py`
- `docs/PHASE20_PATIENT_OWNED_ARCHITECTURE.md`
- `docs/PHASE20_ACCESS_NOTIFICATIONS.md`
- `docs/PHASE20_IMPLEMENTATION_REPORT.md`

Modified:

- `backend/app/workspace.py`
- `backend/app/postgres_store.py`
- `backend/app/document_integration.py`
- `backend/app/main.py`
- `docs/MASTER_IMPLEMENTATION_PROGRESS.md`
- `docs/FRONTEND_API_HANDOFF.md`

The working tree contained unrelated prior-phase work before Phase 20. It was preserved; no unrelated changes were reverted.
