# Phase 2B.2A document API and persistence handoff

The application registers no document route or OpenAPI operation by default. `MEDTWIN_DOCUMENT_API=1` requires workspace authentication and an injected persistence adapter. The application currently supplies no adapter, so setting the flag alone fails startup. Even with an adapter, binary operations require a separate explicit mount choice and private storage and retention adapters. There is no HTTP route or application wiring for chart publication.

## HTTP contract

All routes use the existing workspace session cookie under `/v2/patients/{patient_id}`. The workspace gate requires the clinician-reviewer role, current assignment, and an allowed origin when an Origin header is supplied. The integration rechecks the session and assignment at the persistence boundary. Patient scope comes from the path and reviewer identity from the authenticated session. Extra mutation fields are rejected.

| Route | Request | Success |
| --- | --- | --- |
| `POST /documents` | Multipart `file`, `kind` and optional `supersedes_document_id`; UUID `Idempotency-Key`. PDF only, maximum 6 MiB. Kinds are `lab_report`, `prescription`, and `discharge_summary`. | `202 Document` after quarantine reservation or `200 Document` for exact patient-scoped content duplicates. Exact key replay returns the stored response while the document is accessible. |
| `GET /documents/{document_id}` | No body. | `200 Document`. The status reports expiration even if purge has yet to run. |
| `GET /documents/{document_id}/original` | No body. | `200 application/pdf` with a generic attachment name, no-store and sandbox headers. Requires a live, reviewed or review-required document and verified original bytes. |
| `GET /documents/{document_id}/candidates` | Optional `limit` from 1 to 100 (default 50) and opaque `cursor`. | `200 {items,next_cursor}`. Candidates include the scoped ID, revision, run, parser version, source anchors, extraction status, flags, proposed finding and latest review. |
| `POST /documents/{document_id}/reviews` | JSON `candidate_id`, `expected_revision`, `decision`, optional `note` and `corrected`; UUID `Idempotency-Key`. Correction requires the corrected finding and a note. | `201 Review` with authenticated reviewer, reviewed revision, decision, timestamp, and empty `event_ids`. Exact retries replay the committed review. |

`Document` consists of `document_id`, `kind`, `status`, `received_at`, `expires_at`, `supersedes_document_id` and nullable `failure {code,retryable}`. No storage references, hashes, raw page text or filenames appear in metadata responses. Individual candidate anchors intentionally include matching source text for authorized reviewers. Treat anchor text as untrusted text in the UI. Review bodies are capped at 32 KiB before JSON decoding, inside the existing global request-size limit. Multipart parsing is deferred until after auth and binary capability checks; Starlette may spool a quarantined request to temporary disk.

Route failures use `{error:{code,request_id}}`. Codes cover missing sessions (401), roles and origins (403), absent or out-of-scope records (404), revision, version or idempotency conflicts (409), expiration (410), limits (413), media type (415), validation (422) and service unavailability (503). Rejections in middleware before routing, including the global body-size limit, retain the existing middleware error shape.

## PostgreSQL adapter requirements

These are logical records and constraints for the database teammate. No migration was added.

| Records | Required constraints |
| --- | --- |
| Documents and private blob references | Patient-scoped document and predecessor foreign keys, immutable content hash and byte count, assigned uploader, state and monotonic revision, one active replacement per predecessor, receipt and retention timestamps, opaque blob reference. Serialize upload reservations by patient. Deduplicate by patient, kind, digest and predecessor using null-safe uniqueness for eligible versions. |
| Extraction runs and jobs | Scoped document foreign key, durable queue/outbox, one active run per document, claim/lease ownership and retry bounds, sanitized status and page issue codes. Claim and finalize with document CAS, run identity and retention validation. Reclaim interrupted work without accepting late output from an expired lease. |
| Candidates, revisions and reviews | Patient, document and run scope on every foreign key, immutable evidence and parser version, unique candidate revision numbers, latest review reference and append-only review decisions. Cursor tokens are bound to patient, document, active run and document revision, with deterministic candidate ordering and expiry. |
| Idempotency and audit | Unique patient/actor/operation/key, request fingerprint, stable initial result and publication result IDs where applicable. Write mutation audit with the mutation. Record opaque identifiers and safe outcome codes. Recheck current access before replay. |
| Future publication and provenance | Unique review/candidate revision-to-event links, source document/run/anchor references, authored review and date precision, and compatible history values. Exclude medication-course events. |

`DocumentTransaction.save_upload` commits the reservation, initial receipt and audit together. Blob staging occurs before that transaction completes; uncertain commit outcomes can leave orphaned blobs. Reconcile by comparing staged blob references with committed documents after a grace period. Avoid deleting a blob after an uncertain commit solely because the caller saw an error.

`ReviewTransaction.commit_review` must serialize assignment and session revocation, retention and active-run changes with both CAS operations, the review, audit and replay write. `ClinicalPublicationTransaction.commit` defines the future atomic operation for all of those writes plus history events and provenance. The publisher must derive and validate events server-side from the reviewed snapshot and existing chart, add a unique publication identity, and reject stale or conflicting events before commit. No real database adapter implements either operation here. Test doubles demonstrate calling behavior and failure handling only.

## Deployment gates and Phase 2B.2B plan

The backend and Digital Twin regression run finished with **139 passed, 4 skipped, and 35 warnings**, including 11 new integration tests with synthetic adapters. Three skips require authenticated PostgreSQL and one requires Torch. Live private storage, PostgreSQL document transactions, Linux worker isolation and OCR were unverified in this run.

1. Approve and implement the PostgreSQL adapter with real lock and rollback tests for concurrent upload replay, competing versions, revision CAS, session and assignment revocation, expiration, cursor scope and audit failure.
2. Provision private, access-controlled, encrypted originals and evidence with transport encryption, managed keys, auditable scoped access, encrypted temporary/spool storage, configurable retention, deletion and restore procedures, and orphan and lease cleanup. Verify bounded reads and digests before parsing or serving. Confirm expiry/re-upload policy and retention of accepted provenance.
3. Connect a bounded scheduler to `queue_extraction` and `run_extraction`. Verify concurrency, job lease recovery and retries. Require a non-root, network-denied Linux worker with read-only application files, bounded scratch space and hard resource limits. The existing worker configures a 384 MiB Linux address-space limit, 10 CPU seconds and a 12-second parent deadline. Windows does not enforce the Linux memory limit. OCR remains off by default and needs Pillow, tesserocr and local Tesseract language data.
4. Run authorized loopback integration tests with only synthetic documents, including encrypted or malformed input, download scope and retention, and stale worker completion. Enable the route flag and binary capability only after the adapter and deployment controls are verified. Keep publication unwired until its separate transactional and clinical acceptance tests pass.
