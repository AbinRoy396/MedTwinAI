# Phase 9A PostgreSQL clinical migrations

The existing transaction and advisory-lock migrator applies 001–005 unchanged, then
[006](../backend/migrations/006_clinical_documents.sql) and [007](../backend/migrations/007_clinical_publication.sql).
It verifies PostgreSQL 16 before making changes. Existing document and publication integration tests now use the
versioned schema via the migration runner. The index and JSON-shape checks were reviewed against the actual SQL reads
and writes. No old patient rows are backfilled or reinterpreted.

| Table | Owner migration | Keys, indexes and role boundary |
| --- | --- | --- |
| Workspace patients, users, sessions and assignments | 001–002 | Existing keys and role, patient, session and assignment relationships. Workspace operations only, with narrow clinical reads. |
| Access audit | 002 | Identity PK and sign-in index. Existing append in the same transaction as clinical writes. No new audit table. |
| Documents | 006 | Patient/document PK, patient-scoped predecessor with unique successor, byte size and lifecycle checks, unique deduplication and opaque blob reference. Partial scheduling and retention indexes. |
| Runs | 006 | Patient/document/run PK and scoped FK. Deferred active-run pointer supports atomic claim. Worker writes. |
| Candidates | 006 | Patient/document/run/candidate PK and scoped run FK. Deferred latest-review pointer supports atomic review revision. |
| Reviews | 006 | Patient/document/review PK with scoped candidate FK and unique candidate/revision. Stored object payload. Workspace append. |
| Replays | 006 | Patient/actor/operation/key PK, actor and scoped document FKs, operation-specific receipt check. Workspace append. |
| Laboratory events | 007 | Patient/event PK, stable identity watermark, unique successor, scoped same-analyte correction FK, typed day/instant columns, chronology and watermark indexes. Publisher append. |
| Clinical provenance | 007 | Patient/event PK and unique patient/review, scoped event and exact document/run/candidate/review FKs. Publisher append. |
| Receipts | 007 | Patient/event PK, exact event revision/publication and provenance FKs, committed status and fingerprint constraints. Publisher append. |

Existing repository validation remains responsible for authenticated actor binding, exact correction sequence and
verified payload semantics. The schema does not create authoritative specimen, collection timing or method fields.

The migration tests verified concurrent fresh install, existing-workspace upgrade, ledger replay, rollback on missing
prerequisites and conflicting objects, and foreign-key and uniqueness denial. The initial migration/document/publication
run passed 41 tests with 2 warnings. The expanded migration-only run passed 5 with 2 warnings, both on disposable
PostgreSQL 16.13. The initial fixture conversion exposed a pytest fixture visibility error, corrected by registering
the isolated schema fixture in the backend test configuration.

Before any approved target change, inventory the migration ledger and take a verified backup. If a migration fails,
the transaction rolls back. Diagnose colliding objects or missing prerequisites and reconcile through a separately
reviewed forward migration. Do not stamp versions or drop populated tables. Verify the expected schema, constraints,
role separation and application preflight before taking traffic. No destructive downgrade is provided.
