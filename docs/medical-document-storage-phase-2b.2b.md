# Phase 2B.2B PostgreSQL and private document storage

> Historical phase report. Phase 9 replaced the disposable clinical DDL with [versioned migrations](phase-9a-postgresql-migrations.md).

The repository now includes the PostgreSQL adapter and POSIX private storage adapter. The application still supplies no production document adapter or scheduler. The document flag remains off and setting it alone fails startup. There is no clinical publication operation or medication-course mutation in this integration.

## Database owner contract

The adapter uses the existing SQLAlchemy engine conventions. Deploy the database owner's migration after review. The SQL fixture under `backend/migrations/006_clinical_documents.sql` describes the columns and constraints used in the synthetic transaction tests. It is applied only to a randomly named disposable schema on an explicitly configured loopback PostgreSQL 16 test server, then dropped. It is absent from the migration runner.

| Records | Required contract |
| --- | --- |
| `medtwin_documents` | Composite patient/document primary key and patient-scoped predecessor foreign key, one successor per predecessor, null-safe uniqueness for patient/kind/digest/predecessor, globally unique private reference, lifecycle revision, state, receipt and retention timestamps, worker lease/attempts and purge state. Index patient work discovery and expiry. |
| `medtwin_document_runs` | Composite patient/document/run key, run outcome, lease completion and sanitized issues. The document's active-run foreign key is deferred to allow claims and initial run insertion to commit together. |
| `medtwin_document_candidates` and `medtwin_document_reviews` | Scoped run/candidate keys, immutable original evidence and append-only decisions, and uniqueness for reviewed candidate revision. The latest-review foreign key is deferred and scoped to that candidate. Restrict the service role to updating candidate revision, terminal state and latest-review pointer. Grant review rows INSERT/SELECT only. |
| `medtwin_document_replays` | Unique patient/actor/operation/key, document scope, fingerprint and stored result. Upload responses store their original receipt snapshot. Restrict retrieval and retention of those internal snapshots. |
| Existing workspace tables | Use `medtwin_sessions`, `medtwin_users`, `medtwin_assignments` and `medtwin_access_audit`. The role needs permissions to acquire row locks through the approved authorization queries. Audit includes the patient, actor, opaque document ID and outcome. |

The adapter takes share locks on the session, user and assignment rows until the transaction completes. Logout, role edits and assignment deletion serialize against these locks. If revocation commits first, subsequent authorization fails. Document reads and review mutations lock the patient-scoped document row, and mutations perform revision checks. Review, candidate/document revisions, audit and replay commit in one database transaction. Uploads serialize using patient and replay-key transaction locks. They reserve the identity under those locks, stage and verify the original, then commit the record, receipt and audit. A failed or uncertain database commit can leave an orphaned staged file. A database transaction cannot roll back a filesystem operation.

## Storage and scheduling

Provision a dedicated encrypted POSIX volume outside static roots and an absolute path owned by the non-root API/worker identity. The adapter requires an owner-only `0700` directory and creates `0600` files, uses directory-relative handles, rejects symlink opens, and publishes a staged file using an atomic hard link and filesystem synchronization. Originals are retrieved only after inspection and a SHA-256 check against the stored metadata. Private references are random, authenticated against patient and document scope, and stay within the service. Supply an independent key of at least 32 bytes for the storage-reference HMAC and another for page cursors. Plan rotation with existing references in mind. Provide encrypted storage, encrypted backups, managed volume keys, TLS for database connections and an encrypted private multipart spool before activation. This component expects encryption from the deployment.

A successful upload has a durable quarantined record. A trusted scheduler polls bounded, patient-scoped pending work. Use `queue_extraction` for admission, `run_extraction` to claim and parse through Phase 2A, `recover` after an expired lease, and `retry` for explicitly retryable failures. The default limit is three attempts and the default lease is 60 seconds. Schedule retries with backoff and a bounded worker pool. Completion requires the active lease and document revision, so a late worker cannot overwrite a recovered run. Expiration first revokes access in the database, then purges the original with an idempotent retry path. Agree on retention for raw candidate text, review evidence, replay metadata, backups and legal holds separately. Purging the original does not erase those database records or guarantee physical media erasure.

Reconcile old unreferenced blobs under the exclusive storage maintenance lock used by `reconcile_storage`. Every staging transaction takes the matching shared lock. Maintain one isolated database/volume pairing for that lock and scan, keep the grace interval, and run the reconciler with credentials scoped to that deployment. File deletion and its audit are separate system effects; the maintenance process must also log and reconcile partial runs.

## Activation checklist

- [ ] Database owner approves, provisions and tests the migration, grants, indexes and retention jobs on the target PostgreSQL 16 deployment.
- [ ] Operations provisions encrypted private volume and multipart spool, separate managed HMAC keys, backup/restore and purge controls, and verifies storage exhaustion behavior.
- [ ] Verify non-root Linux worker filesystem and network containment, CPU and memory bounds, job leases and recovery, and combined API, database and storage behavior in one target environment. Keep the worker unwired until those checks pass.
- [ ] Verify authorization and revocation with the deployed API, including downloads and audit failure, then explicitly inject approved adapters and enable the document gate and binary capability on loopback.
- [ ] Keep chart publication and medication changes disabled. Clinical promotion requires separate approval, a transactional implementation and independent tests.

## Verification scope

The disposable PostgreSQL 16.13 tests exercised real transactions with synthetic records and a test-only Windows filesystem bridge. The non-root Linux component probe verified private directory and file permissions, scope binding, tamper detection and cleanup, simulated disk-full handling, memory and CPU limits, and timeout behavior. The Linux host rejected creation of a network namespace for the unprivileged probe, so network containment and combined Linux deployment were not verified. Live OCR was not exercised.

The final backend and Digital Twin run finished with **147 passed, 0 failed, 4 skipped and 35 warnings**. It includes eight document tests against PostgreSQL 16.13. The four skips were three authenticated workspace tests and one Torch test. The three workspace tests passed in a separate authenticated run with **0 failed, 0 skipped and 23 warnings**. The Linux probe finished with **5 passed, 0 failed and 0 skipped**.
