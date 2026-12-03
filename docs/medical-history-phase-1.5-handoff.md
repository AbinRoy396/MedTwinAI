# Medical history integration and document processing design

The first integration target is one clinician and 10–20 synthetic patients. Existing assignment checks remain the authorization boundary, including when additional clinicians join. This handoff specifies the implemented Phase 1 API and a proposed Phase 2 contract for review. It introduces no new endpoint or storage behavior.

## Phase 1 verification and gaps

The backend and Digital Twin suite finished with **86 passed and 4 skipped**. After applying migrations to an isolated loopback PostgreSQL 16.13 instance, all **3 authenticated workspace integration tests passed** separately. The optional Torch check remained skipped. Additional synthetic API probes confirmed that unknown document references are accepted, incorrect correction references, timezone-naive timestamps, and caller-supplied authors are rejected, and a single stop can close two overlapping courses with the same medication name.

The read model orders dated events by UTC clinical time, then recorded time and event ID, with undated events last. Exact EHR encounter replays are deduplicated, and same-time conflicting chart measurements remain visible. Existing tests submit consultations out of order, retain original patient reports after a correction, preserve chart-based medication alerts despite conflicting report values, and verify future starts and stops. PostgreSQL coverage checks two authenticated clinician authors, assignment boundaries, protected medication writes, and exclusion of researchers from full history. [Projection](../ai/digital_twin/medical_history.py) · [Synthetic history tests](../backend/tests/test_medical_history.py) · [Workspace integration tests](../backend/tests/test_workspace.py)

| Area | Verified behavior or inspected gap |
| --- | --- |
| Provenance | Authenticated clinician authorship is `clinician_recorded`. Patient reports are `patient_reported`; the recorded account is the submitter. Neither status adjudicates a document or its contents. Patient self-service has no existing identity or permission model. |
| Corrections | The POST retains both records and checks that the reference belongs to an existing event of the same type for the same patient. There is no single current revision, branching policy, or optimistic version check. |
| Medication boundaries | Active courses use an inclusive start and exclusive stop. Medication reconciliation matches names, so a stop can close multiple overlapping same-name courses. Existing tests do not establish distinct-course reconciliation. |
| Sources and pagination | Submitted UUIDs persist. Some history rows use derived IDs that can change when source fields change. A document UUID can be accepted as a reference without a document existence or ownership lookup. GETs return whole arrays without cursors. |
| Regression gaps | Add targeted coverage for cross-patient and wrong-type correction references, overlapping correction attempts, timestamp ties and undated entries, simultaneous same-name courses, and assignments revoked while a write waits. Phase 2 security and parser cases below are planned tests. |

## Current frontend contract

Use the existing cookie session and same-origin or configured allowed-origin requests. The table applies to authenticated PostgreSQL mode. The loopback synthetic demo is a separate mode and should not drive role-gating decisions.

| Route | Body and successful response | Permission |
| --- | --- | --- |
| `GET /patients/{patient_id}/medical-history` | No body. HTTP 200 with chronological `MedicalHistoryEvent[]`. | Administrator or assigned clinician reviewer |
| `GET /patients/{patient_id}/medication-history` | No body. HTTP 200 with the same event shape filtered to start, change, stop and saved medication check. | Administrator or assigned clinician reviewer |
| `POST /patients/{patient_id}/medical-history/consultations` | Common submission fields and optional `diagnoses` and `notes`. HTTP 200 with the parent consultation event. | Assigned clinician reviewer |
| `POST /patients/{patient_id}/medical-history/patient-reports` | Common fields, required `observation_name`, optional nullable `value` and `unit`. HTTP 200 with the patient report event. | Administrator or assigned clinician reviewer recording a report |
| `POST /digital-twin/{patient_id}/medications` | `drug_name`, `dose` and `event_type`; optional `route` and `frequency` default to oral and daily. Optional ISO dates `started_at`, `stopped_at`, `recorded_at`, and text `indication`, `prescriber`, `notes`, `source`. HTTP 200 with the recorded medication event and effective dates. | Administrator or assigned clinician reviewer. Reviewer identity supplies `prescriber`. |
| `GET /digital-twin/{patient_id}/medications/context` | No body. HTTP 200 with `current_medications`, `conditions`, `measurements`, `age`, `missing`, `measurement_conflicts`, `recorded_allergies`, `allergy_status`, `allergy_records`. | Administrator or assigned clinician reviewer |

Common POST fields are a client-generated UUID `event_id`, a non-future, timezone-aware ISO 8601 `occurred_at`, and a 1–160 character `title`. Optional `document_reference` and `corrects_event_id` are nullable UUIDs. Consultation `diagnoses` allows up to 30 values of 1–120 characters, and `notes` allows up to 2,000 characters. Report `observation_name` allows 1–120 characters, `value` must be finite when supplied, and `unit` allows up to 40 characters. Omitted report values remain missing and are flagged. The server supplies authorship and recorded time for history submissions.

```typescript
type MedicalHistoryEvent = {
  patient_id: string;
  event_id: string;
  event_type: string;
  occurred_at: string | null;
  recorded_at: string | null;
  source: string;
  author: string | null;
  verification_status: "unverified" | "patient_reported" | "clinician_recorded";
  document_reference: string | null;
  corrects_event_id: string | null;
  quality_flags: string[];
  data: Record<string, unknown>;
};
```

Render `data` by event type. For example, observations expose name, value and unit, and consultation-derived diagnoses and document references expose their linked event ID. An unknown event type should render with its timestamps and source. Show chart and patient-report provenance separately. A receive time must never stand in for a missing clinical date. Medication context observations include name, value, unit, measurement time, recorded time, and source. The existing medication write route uses the recorded timestamp when an effective start is omitted, or for a stop when neither stop nor start was provided. Pass the documented clinical timestamps explicitly.

For history retries, reuse the same event UUID and normalized body under the same account and patient. A duplicate returns the stored event, while changed content or author returns 409. The medication mutation also supports the existing UUID `Idempotency-Key` header in authenticated PostgreSQL mode. Current errors use `{"detail":"..."}` or, for schema validation, `{"detail":[{"type":"...","loc":[...],"msg":"..."}]}`. Expect 401 for missing or expired sessions, 403 for permission or assignment failure, 404 for an authorized lookup of a missing patient, 409 for conflicting replay, and 422 for invalid fields, date semantics or correction references. The medication event route returns 400 for an unknown enum value and 422 for a disallowed event kind or reversed interval. The global body cap may produce 413. There is no patient account, upload endpoint, or pagination in Phase 1. Research consent gives access only to the existing pseudonymous research projection. [Phase 1 contract](medical-history-phase-1.md)

## Proposed API and database interface

For the pilot, staff may upload a patient-supplied synthetic document for an assigned patient. Self-service must await an approved patient-account and ownership contract. It must not reuse an unauthenticated route or take ownership from a user-entered patient ID. Assigned clinicians review their own patients; administrators may manage assignments and quarantine operations within approved privileges. Researchers see no documents or extraction candidates.

| Proposed route | Proposed contract |
| --- | --- |
| `POST /patients/{id}/documents` | Multipart with one file, declared kind (`lab_report`, `prescription`, `discharge_summary`), and UUID `Idempotency-Key` header. HTTP 202 with `document_id`, `status`, `kind`, and optional `duplicate_of`. Return 409 for key reuse with different bytes or metadata, 413 for size limits, 415 for unsupported media, and 422 for invalid document metadata. |
| `GET /patients/{id}/documents/{document_id}` | HTTP 200 with document metadata and status. An authorized original-file action, if approved, streams a verified attachment separately. Internal storage references are never returned. |
| `GET /patients/{id}/documents/{document_id}/candidates` | HTTP 200 with candidate ID and revision, kind, raw and normalized fields, quality flags, parser version, and source location. Each candidate has separate extraction and review status. |
| `POST /patients/{id}/documents/{document_id}/reviews` | Idempotency key plus candidate ID, expected revision, `accept`, `correct_and_accept`, or `reject`, and structured corrections when needed. HTTP 200 with review ID, disposition, and materialized event IDs when applicable. Return 409 on a stale candidate revision or conflicting retry; return 422 for unconfirmed required fields. |
| Versioned history read | Add a separately versioned paged representation, leaving the Phase 1 arrays available. Proposed default 50 rows, max 100. Return `{items,next_cursor}`, with null cursor at the end. |

Agree on one error policy for both nonexistent and out-of-scope document IDs before frontend integration. Keep responses and audit logs free of document content. Every stage, including download, review, retry and page continuation, rechecks access against patient scope.

The database and storage teammate should provision the following logical records and transaction guarantees:

1. **Document and blob.** Server-generated document UUID, patient scope, uploader actor ID, declared and detected type, byte count, SHA-256, immutable private blob reference, receipt time, state, and retention class. Store display names only if needed and never use them as object keys. Model quarantine and accepted-original visibility separately. Support cleanup of orphaned staged blobs and audit their disposition.
2. **Retry and duplicate identity.** Unique retry key scoped to patient, actor, and operation, with a fingerprint of bytes and normalized upload metadata. Same-key matching requests replay the stored result, and mismatches return 409. Propose exact-byte duplicate detection scoped to patient and kind with a transaction-safe uniqueness or reservation rule. Keep independent upload attempts in audit history. Never reveal another patient's matching digest. Similar documents remain separate until a reviewer links them.
3. **Candidates, provenance and revisions.** Persist document, extraction run, source anchor, and candidate IDs independently of array offsets. Source anchors include page and span, table cell, or image bounding box and extraction version. Clinical event IDs are immutable, event revisions have distinct IDs, and each correction references the superseded revision in the same patient scope. Use compare-and-swap on the reviewed revision to prevent concurrent acceptance of stale candidates.
4. **Medication courses.** Persist a durable course UUID independent of raw spelling or dose. Store drug mapping, raw text, intended action, effective start and stop, recorded time, timezone/date precision, author, and source revision. Preserve parallel courses. Unknown dates stay unknown. A stop or replacement targets a reviewed course ID and uses an exclusive effective stop.
5. **Paging and atomic publication.** Order by undated flag, clinical time, recorded time and immutable event ID. Index that key by patient. Give cursors patient/filter scope and a snapshot watermark, and sign or validate them server-side. Capture a consistent visibility boundary so a new or backdated event cannot silently slip into a continuation. Commit accepted revision, chart state, history entry and audit together, or guarantee equivalent publication with an idempotent transactional outbox.

## Phase 2 processing architecture

Use PDF, PNG and JPEG in the first pilot. A proposed 6 MiB per-file limit leaves headroom within the existing 8 MiB request cap; page, pixel, processing time and decompression budgets require approval. Detect media server-side, reject type mismatches, encrypted or unsupported structures and over-budget content, generate storage keys, and quarantine the original outside served paths. Give a worker read-only access to its allocated original and bounded scratch space, with networking disabled. Inspect content in an isolated process. [OWASP File Upload Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/File_Upload_Cheat_Sheet.html)

Extract native text where possible and use OCR only for pages with inadequate native text. Preserve source spans or bounding boxes, engine version, raw values, alternate readings, and uncertainty flags. Parse structured candidates for laboratory values and units, observation dates, medications, and clinical terms. Missing dates stay null, and ambiguous dates retain raw text. Use deterministic validation and a controlled vocabulary. Any LLM assistance produces untrusted candidate suggestions with source evidence.

Expose candidates with source context for explicit clinician review. The reviewer may correct, accept, reject or request clarification. Acceptable observations enter the existing chart-backed history path with reviewer, source and revision links. Correcting a value creates a new revision and retains the original. Conflicting accepted observations stay traceable; a reviewer must explicitly resolve which result may inform derived state. An extracted prescription proposes a change with an identifiable target course. Simple confirmation of extracted text does not apply a start, stop, or change to documented medication state.

Only accepted and published observations can update the Digital Twin. Existing predictions remain historical, and document processing does not trigger prescribing, new clinical thresholds or treatment-effect inference. Work items can use `quarantined → queued → extracting → review_required → reviewed`, plus `rejected` and `failed`. Failed jobs record a sanitized code, stage, and opaque correlation ID. Keep raw OCR, filenames and patient data out of logs and public errors. Allow bounded retry of transient failures using the same source document and a new extraction-run ID.

## Proposed implementation files

- `backend/app/document_routes.py` and `backend/app/document_schemas.py` for the approved contracts and authorization hooks.
- `backend/app/document_service.py` and `backend/app/document_storage.py` for lifecycle orchestration, scoped private storage, and retry behavior.
- `ai/ehr/document_extraction.py` and `ai/ehr/document_normalization.py` for parser/OCR adapters, source anchors and normalization.
- `backend/tests/test_document_workflow.py` and `backend/tests/fixtures/synthetic_documents/` for the synthetic test suite. The database teammate owns persistence and migration files. Existing history and Digital Twin modules would receive accepted observations through a reviewed adapter.

## Test plan and acceptance criteria

| Synthetic case | Required outcome |
| --- | --- |
| Wrong or incompatible units | Preserve source value and unit, flag the candidate, and require correction or reviewer disposition before state use. |
| Exact duplicate uploads and concurrent retries | One committed upload workflow within scope; same-key retries return the original result. Different content on the same key returns 409. Other patients learn nothing about matching bytes. |
| Ambiguous medication names and parallel courses | Preserve raw spelling and alternatives. No chart write without a reviewed identity, target course and explicit action. |
| Missing dates and OCR errors | Keep unknown dates null. Flag ambiguous or low-confidence fields and show their source anchor. No silent date or decimal substitution. |
| Conflicting reports and concurrent correction | Preserve both sources. Require explicit resolution for state use. Stale reviews fail and accepted corrections remain traceable. |
| Unauthorized access | Exercise another patient's ID, expired session, revoked assignment, retry and cursor replay. Status, candidates, originals and review mutations remain protected. |
| Disallowed or malformed files | Use inert fixtures with wrong signatures, truncated structure, benign active-content markers and limits exceeded. Quarantine or reject before review; workers fail within resource bounds and logs contain only safe codes. |
| Pilot end-to-end | One assigned clinician processes multiple synthetic documents across 10–20 patients. Confirmed observations appear once in chronological history with source links and affect eligible Digital Twin inputs; rejected and pending candidates leave chart state unchanged. |

## Decisions blocking implementation

- Frontend and backend must agree on staff-assisted pilot access, clinician review and conflict UI, paging envelope, and opaque-ID handling. Patient self-service requires a separate identity and ownership decision.
- The database and storage teammate must approve blob ownership and retention, authorization for original access, retry and duplicate scope, revision identity, and the chart publication transaction boundary.
- The clinic workflow owner must define who can accept an observation, who can authorize a medication course change, and when conflicting or missing data may affect derived state.
- The team must choose supported document formats, parser/OCR engines, accepted units and label mappings for the fixture set, and concrete resource budgets. Implementation starts only after these contracts are agreed.
