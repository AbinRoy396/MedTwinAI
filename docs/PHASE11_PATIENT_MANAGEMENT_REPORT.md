# Phase 11 patient management and manual clinical data entry

## Implemented scope

The workspace already provided administrator patient creation, patient listing and detail, assigned clinical history
reads, clinician consultations and patient reports, and legacy Twin, medication and allergy operations. The existing
authenticated PostgreSQL suite passed three tests before changes. The generic Twin vitals and event routes remain
outside the clinician allowlist.

Phase 11 adds optional query and limit parameters to the existing scoped patient list, an administrator-only
demographic PATCH and an assigned-clinician manual history POST. A GET on the same history collection returns
all versions or only unsuperseded entries. History and Twin summary include the new record type. Unsupported metadata
and clinical meanings remain explicit.

| Change | Files |
| --- | --- |
| Typed record details, finite/unit/time validation, append and correction semantics | [manual_clinical_entry.py](../backend/app/manual_clinical_entry.py) |
| Search, profile patch, manual routes and summary | [main.py](../backend/app/main.py) |
| Narrow allowed patient route and clinician POST | [workspace.py](../backend/app/workspace.py) |
| Existing Twin event representation and normalized history | [models.py](../ai/digital_twin/models.py), [medical_history.py](../ai/digital_twin/medical_history.py) |
| Authenticated synthetic regression | [test_phase11_workspace.py](../backend/tests/test_phase11_workspace.py) |
| Request, response, error and correction handoff | [FRONTEND_API_HANDOFF.md](FRONTEND_API_HANDOFF.md) |

## Authorization and persistence

The manually recorded entry uses the existing clinical event collection and patient-scoped workspace transaction.
New patient operations revalidate the session and role inside the transaction using the existing scoped PostgreSQL
lock functions. Clinician operations additionally hold the assignment lock. The service derives author and recorded
time from the session and server. Event identifier, patient scope and correction predecessor are checked independently.
A correction must match the existing evidence kind and its semantic identifier. Two competing successors cannot both
commit. The existing audit and Twin write transaction roll back together. Generic event creation cannot forge the
manual event type. No migration or parallel patient/history table was needed.

The new evidence remains clinician-recorded in the saved and projected Twin. Arbitrary labs can retain optional code,
numeric or qualitative value, original units, reference interval, specimen, acquisition/report timestamps, provenance
and supplied interpretation. Unknown values remain unknown. Existing validated code/unit pairs are reused where applicable.
The current manual view reports unsuperseded records, not the latest reading per analyte or an inferred medication course.
An independently recorded observation remains independent. Medication details document a clinician's statement without
creating an order or changing therapy. New evidence is isolated from model readiness, automatic trends, legacy exposure
calculation and the committed PDF lab ledger.

## Verification and Phase 12

The separate authenticated PostgreSQL run passed 7 tests, 0 failed/skipped, 23 warnings in 11.43 s. Four new
cases covered creation/retrieval, search and scoped roles, all manual record types, demographic synchronization,
input rejection, idempotent replay, concurrent correction, stored provenance and audit rollback. An earlier rerun hit
the real sign-in throttle after reusing a disposable database. The verification moved to a fresh database and independent
synthetic loopback sources. Runtime authentication policy was unchanged.

The non-root WSL Bubblewrap and PostgreSQL composition run passed 10, 0 failed/skipped, 6 warnings in 33.21 s.
This reran the existing document, publication, isolated pilot, runtime and role tests. It does not validate a deployed
system or clinical effects.

Phase 12 can start on private photo and study ingestion design, using the existing document lifecycle, scoped provenance
and synthetic fixtures. Define format, size, metadata and access contracts before exposing any route. Durable medication
course identity, Phase 13 verified OCR mapping, independent clinical validation and frontend forms remain separate work.
No running workspace was redeployed by this change.

The complete Windows regression on disposable PostgreSQL 16.13 passed 392 with 0 failures, 14 skips and 39 warnings
in 124.14 s. Thirteen skipped cases passed in the separate authenticated or WSL runs above; the optional Torch artifact
test remains unavailable. Runs overlap and are not summed. No frontend source, trained artifact, threshold,
medication safety rule or production feature gate changed.
