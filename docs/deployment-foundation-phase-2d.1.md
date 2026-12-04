# Phase 2D.1 deployment foundation

> Historical phase report. Phase 9 replaced the disposable clinical DDL with [versioned migrations](phase-9a-postgresql-migrations.md).

Runtime startup now validates configuration and checks the existing workspace migration ledger without running migrations. The Compose and CI startup sequence provisions the database explicitly before starting the API. All clinical deployment capabilities remain disabled. The document and publication adapters are exercised only in isolated synthetic tests.

## Startup and preflight

For a clean loopback Compose installation, start the database, run the existing standalone migrator and then start the application.

```sh
docker compose up -d --wait db
docker compose run --rm --build --no-deps backend python -m app.migrate
docker compose up --build --wait
```

The local Compose example shares a development database credential. In an approved deployment, use a separate migration identity and grant the runtime only read access to the migration ledger. For non-Compose startup, run `python -m app.serve --check` from the backend import environment. The Compose health check combines this dependency check with the existing HTTP health endpoint. JSON storage still requires explicit unauthenticated local development. Clinical flags set to anything other than `0` stop the launcher.

The operator-only `python -m app.serve --check-clinical-foundation` reports missing prerequisites using fixed codes. It requires four separate file-backed DSNs targeting one PostgreSQL instance and database, a successful PostgreSQL 16 TLS connection using `sslmode=verify-full`, and the expected clinical tables. It checks the private document root and retention settings. Table visibility alone does not prove an approved migration or effective grants. The command always reports `target_security_approval_required` and exits without activation.

| Setting | Requirement |
| --- | --- |
| `DATABASE_URL_FILE`, `MEDTWIN_WORKER_DATABASE_URL_FILE`, `MEDTWIN_PUBLICATION_DATABASE_URL_FILE`, `MEDTWIN_PROJECTION_DATABASE_URL_FILE` | Absolute paths to managed secrets. Use `postgresql+psycopg` DSNs with distinct credentials, a verified server certificate and an approved CA if needed. The inline and file settings are mutually exclusive. The runtime API consumes only its own DSN. Run the four-role probe in a separate operational context. |
| `MEDTWIN_PRIVATE_DOCUMENT_ROOT` | Dedicated absolute POSIX path, owned by the service UID and mode `0700`, outside served directories. The adapter uses `0600` objects and validates scope, integrity and staging. |
| `MEDTWIN_STORAGE_SCOPE_KEY_FILE`, `MEDTWIN_CURSOR_SIGNING_KEY_FILE` | Separate managed secret files with at least 32 bytes each in hexadecimal. These are HMAC keys. Encrypt the volume and backups separately with managed encryption keys. |
| `MEDTWIN_DOCUMENT_RETENTION_DAYS` | Explicit integer from 1 to 3650, subject to the approved retention policy. Verify expiry, legal holds, backup expiry and orphan cleanup. |

Provision encrypted storage and secure secret mounts outside the repository. Confirm encryption using the host or storage provider's evidence and verify restore and rotation under the intended service identities. Reject exposure through a static directory or public URL. The code checks permissions but does not infer encryption from a path or environment value. Ensure SQL parameter/error detail logging is restricted at the database and proxy as well as in the application.

## Database migration and privilege handoff

The approved migration directory contains only workspace migrations 001–005. Document and publication tables are missing from the approved schema. The [document fixture](../backend/migrations/006_clinical_documents.sql), [publication fixture](../backend/migrations/007_clinical_publication.sql) and [Phase 2C.3A handoff](clinical-integration-readiness-phase-2c.3a.md) specify the tested table shapes. The fixtures are disposable-test DDL, outside the migration runner.

The database teammate should approve the document, run, candidate, review, replay, lab-event, provenance and receipt tables. Preserve composite patient-scope FKs, one active successor, one receipt per event and publication per review, typed date precision, an identity watermark with `CACHE 1 NO CYCLE`, the chronology and watermark indexes, and append-only evidence. Keep the workspace audit insert in the same transaction as publication. Add scheduler claim and retention indexes based on target query plans. Verify backfill and constraints before activating any service.

| Role | Required permissions for the future wiring |
| --- | --- |
| Workspace API | Existing workspace and auth operations, scoped by the application. Document capability needs document read and insert, controlled lifecycle and candidate revision updates, append of reviews and retries, and audit append. Keep schema DDL, ledger writes and evidence deletion outside this role. The document capability probe does not cover the existing legacy login credential query. |
| Document worker | Read document and run state, update claim/lease/status/attempt fields, insert runs and candidates, finalize extraction outcomes, append audit. Separate retention/purge maintenance privileges from ordinary parsing. No session administration, review edits, ledger writes or Twin writes. The isolated PDF parser subprocess receives no database secret. |
| Clinical publisher | Read scoped review, candidate, document and chart evidence. Append event, provenance, receipt and audit in one transaction. No update or delete on historical rows, no document state change, and no Twin or medication writes. |
| Clinical projection | Read scoped ledger, provenance, receipt and reviewed evidence, and existing chart inputs for conflict checks. No clinical DML, DDL or credential-digest access through this capability. |

PostgreSQL requires update privilege for the repository's current locking reads, including `SELECT ... FOR SHARE` on sessions and assignments and `FOR UPDATE` on documents. The disposable PostgreSQL role probes verify the denial under a plain read grant. They do not demonstrate complete application execution under restricted production roles. Before activation, agree on narrow lock functions or an equivalent policy that preserves transaction ordering without granting general updates to read roles. For a function-based design, lock the session and user by digest, lock an assignment by authenticated actor and patient, and lock a document by patient and document UUID, all in the caller's transaction. Use fixed schema qualification and search path, revoke public execution and grant only the appropriate role access. Test revocation, stale candidates and forbidden direct writes with those roles before replacing the current lock calls. Table grants alone do not enforce patient isolation. The tested service checks remain necessary.

## Storage and container deployment

Docker was unavailable. The base configuration was reviewed for UID 10001, loopback-published ports, the read-only backend root and temporary mount. It does not deploy the isolated worker or an encrypted document volume. Verify the intended Docker or Linux runtime separately, including UID ownership, a private quota-bounded spool, worker CPU and memory limits, process count, read-only mounts, denied parser networking and safe termination. The verified WSL Bubblewrap environment confines the parser with a 16 MiB scratch mount and existing CPU, address-space and wall-clock limits.

The synthetic rehearsal exercises real PostgreSQL and POSIX storage with authenticated API handlers, isolated extraction, transactional publication, projected history and read-only Twin candidates. It does not run an always-on worker or publication API. Before activation, repeat the rehearsal under target service accounts and test scheduled lease recovery, disk exhaustion on the encrypted original volume, backup and restore, audit rollback, session expiry and assignment revocation.

## Verification results

| Environment and suite | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Windows backend and Digital Twin regression, including disposable PostgreSQL 16.13 schemas | 213 | 0 | 8 | 35 |
| Windows authenticated PostgreSQL workspace, after explicit migration | 3 | 0 | 0 | 23 |
| Non-root WSL Linux composed workflow on disposable PostgreSQL 16.13 | 6 | 0 | 0 | 141 |
| Non-root WSL Linux storage and worker probes | 5 | 0 | 0 | 0 |

The Windows skips were three authenticated workspace tests and four Linux-only composition tests that passed in the separate runs, and one Torch test because Torch was unavailable. The WSL composition run deselected the Windows pilot benchmark. The explicit startup check rejected an unmigrated workspace and passed after migration. The WSL probes exercised private permissions, simulated storage exhaustion, CPU and memory bounds, and timeout handling. Docker and the intended deployment were not run. Encrypted storage, managed key rotation, TLS with target credentials, and complete execution with least-privilege target grants remain unverified.

## Next phase

Approve migrations and the narrow lock/grant contract, provision encrypted storage and secret mounts, and verify the complete synthetic workflow on the intended target. Keep document APIs, the background worker, publication, automatic Twin updates and document-driven medication changes disabled during that work.
