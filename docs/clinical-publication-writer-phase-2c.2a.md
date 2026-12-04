# Phase 2C.2A transactional laboratory publication

> Historical phase report. Phase 9 replaced the disposable clinical DDL with [versioned migrations](phase-9a-postgresql-migrations.md).

`PostgresClinicalPublication` implements the internal writer against a proposed PostgreSQL schema. It is absent from application startup, API routing and background jobs. Its ledger is append-only and separate from the existing Twin snapshot. The history API does not project this ledger yet.

## Transaction and locking

1. Start one READ COMMITTED document transaction. Take the existing workspace-wide shared lock and scoped patient write lock, in the same order as the chart and assignment services. This serializes publication with cooperating history edits and other publications for the same patient.
2. Rebuild the plan from the current session, role, assignment, locked document, active candidate revision and accepted review. Reuse the document repository session and assignment share locks to fence concurrent role changes, logout and revocation. Compare the authoritative event, fingerprint and expected revisions against the request. A plan is never a source of clinical values.
3. Read both the publication ledger and legacy chart observations before deciding eligibility. Block conflicting values, duplicates, unit mismatches and unresolved time precision according to the existing preparation policy. A legacy midnight is treated conservatively as day precision for comparison because import may have expanded a date to midnight. Unknown legacy time stays unresolved. Unknown standalone legacy lab mappings or a malformed Twin block publication. This reader recognizes chart measurements and explicit laboratory events, with no inferred analyte or conversion.
4. Write the history event, provenance, receipt and workspace audit on the same connection. Recheck session and document expiry near commit. Return the receipt only after the transaction commits. Insert, audit or commit failures propagate and leave the transaction rolled back. Application-layer authorization is not used by this writer.

The audit action contains opaque event and document identifiers and records the actor, patient, outcome and timestamp. Source evidence and clinical values are retained in the scoped event payload, not in the audit action.

## Idempotency and corrections

The patient-scoped deterministic event UUID derives from the source review lineage. The fingerprint covers the full proposed event, including any correction target. An exact retry with a still-current authorized review receives the stored receipt. Altered payloads or a changed correction target for the same identity conflict. Patient locking and unique constraints prevent two committed publications of the same review. The receipt binds patient, event, source review, event revision, publication timestamp, fingerprint and committed status.

An explicit correction appends a new event with an incremented revision and a link to the previous scoped event. Original event values and provenance remain unchanged. A unique predecessor constraint prevents competing successors. This writer only corrects ledger events with durable scoped IDs and foreign keys. Legacy projection observations participate in conflict checks and require a separate durable identity and reconciliation design before they can be correction targets. The writer holds no Digital Twin or medication writer.

## Database owner handoff

The document migrations and this publication schema both require owner approval. [Disposable PostgreSQL fixture](../backend/migrations/007_clinical_publication.sql)

| Table | Required constraints and access |
| --- | --- |
| `medtwin_clinical_lab_events` | Patient-scoped immutable event key, positive revision, lab code, publication timestamp and payload. Scoped correction FK to the same lab code and at most one successor per predecessor. Index patient and lab code for conflict reads and chronology. |
| `medtwin_clinical_lab_provenance` | One row per event and one publication per source review. Composite FK to the exact patient/document/run/candidate/review identity and scoped FK to the history event. |
| `medtwin_publication_receipts` | One receipt per patient/event. Composite FKs bind the event revision and timestamp and the provenance review. Validate SHA-256 fingerprint format and committed status. |
| Existing workspace and document tables | Keep the existing transactional audit insert, active run and reviewed revision constraints, and session and assignment locking permissions. Ensure every live chart writer uses the same patient lock order. |

Grant insert/select to the eventual writer for the three ledger tables. Document and approve any retention administration separately from publication privileges. A future API must sanitize database exceptions. Runtime schema creation, automatic enablement and production publication routes are absent.

## Verification

The backend and Digital Twin regression run finished with **184 passed, 0 failed, 8 skipped and 35 warnings**, including 16 new publication integration cases on disposable PostgreSQL 16.13. The tests cover transaction rollback on event, provenance, receipt and audit failures, authorization revocation, replay races, competing corrections, and unchanged Twin and medication snapshots. Three skipped workspace cases passed in a separate authenticated run with **0 failed, 0 skipped and 23 warnings**. Four skipped deployment cases require the Linux composition environment, which was unavailable for this run. One skipped case requires Torch. The tests verified the disposable schema and did not verify approved migration grants or target deployment behavior.

## Phase 2C.2B activation prerequisites

1. Approve and apply database-owned document and publication migrations, append-only permissions and indexes. Repeat atomicity, conflict, retry and revocation tests with the target roles and deployment.
2. Review legacy-source coverage and date precision, and agree on durable identity and reconciliation for legacy correction targets. Connect a read-only ledger projection to longitudinal history while preserving linked prior observations.
3. Verify the committed-receipt Digital Twin projection with historical corrections and no look-ahead. Keep Twin and medication course writes separate.
4. Resolve remaining document deployment gates from Phase 2B.2C and review a separately authorized publication API. Keep all features disabled until the target has passed verification.
