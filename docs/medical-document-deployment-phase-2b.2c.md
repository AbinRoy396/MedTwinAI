# Phase 2B.2C deployment readiness

> Historical phase report. Phase 9 replaced the disposable clinical DDL with [versioned migrations](phase-9a-postgresql-migrations.md).

The document workflow passed a synthetic composition test in non-root Ubuntu under WSL, using PostgreSQL 16.13 bound to loopback, the real private POSIX store, the existing authenticated HTTP handlers exercised through ASGI, and a Bubblewrap-isolated parser. The application still supplies no production document adapter or scheduler. Setting `MEDTWIN_DOCUMENT_API=1` alone fails startup. Clinical chart publication and medication-course writes remain unwired.

## Verified configuration and limits

- The isolated parser runs as a non-root user in new namespaces. It receives PDF bytes over stdin, with a read-only Python runtime and worker script, a minimal device mount, and a 16 MiB temporary filesystem. It receives no application environment, database credentials, or private document volume. The probe observed a read-only root and runtime, no host marker access, only a loopback interface, and inability to connect to the live host PostgreSQL port. The actual PDF extraction ran using this same launch profile. No isolated launch failure falls back to the native parser.
- The parser's existing 384 MiB address-space limit, 10-second CPU limit and 12-second parent deadline remain in place. This profile requires Linux, `/usr/bin/bwrap` with namespace and sized-tmpfs support, a base Python runtime under `/usr`, and an optional dedicated read-only virtual environment. Keep credentials out of the installed runtime tree. The API process with database and storage access remains outside the parser namespace.
- Uploads accept at most 6 MiB per PDF and cap the multipart body at 6 MiB plus 64 KiB. Accepted multipart bodies stay within the in-memory spool limit. Test the existing ingress request limit and deployment concurrency bounds alongside this per-request cap.
- Private staging uses a dedicated POSIX root owned by the service identity with mode `0700`, files at `0600`, scope-bound opaque references, flush and atomic link operations, and integrity verification. The record stays quarantined until the scheduler claims it. Reads check authorization, retention and digest before sending the original. Expiration and orphan cleanup were exercised. Disk exhaustion on the original volume was simulated; the parser scratch limit was exercised directly.

## Database owner migration specification

The approved migration directory still lacks document tables. [Phase 2B.2B database contract](medical-document-storage-phase-2b.2b.md) and [synthetic schema fixture](../backend/migrations/006_clinical_documents.sql) describe the required shapes. The fixture ran only in disposable PostgreSQL schemas. The database teammate needs to supply the approved migration and target grants, with verification for:

1. Composite patient/document/run/candidate foreign keys, deferred active-run and latest-review references, monotonic revisions, and immutable extraction evidence. Grant append access to review rows and restrict candidate updates to revision and review pointers.
2. Null-safe uniqueness for document deduplication, one successor per predecessor, uniqueness per reviewed candidate revision, and replay uniqueness by patient, actor, operation and key. Index scheduler discovery, expiration and candidate pagination.
3. Existing session, user and assignment row locks, scoped reads, and transactional review/audit/idempotency. Preserve rollback on audit or connection failure and verify that the target grants permit required row locks.
4. Durable lease and outcome records, bounded retry policy, expiry and orphan reconciliation. Document separate retention policies for source blobs, extracted evidence, reviews, audit, replay records and backups.

## Activation checklist

- [ ] Apply the database teammate's approved migration and least-privilege grants on the target PostgreSQL 16 instance. Repeat constraint, rollback, concurrency, recovery and revocation tests there.
- [ ] Provision an encrypted per-deployment private volume and encrypted backups, managed encryption keys, separate storage-reference and cursor HMAC keys, and verified database transport. Verify retention and recovery, actual original-volume quota and exhaustion, and ingress concurrency limits. The synthetic WSL storage used a private temporary directory and did not establish encryption at rest.
- [ ] Validate target container or service execution as non-root with read-only application files, no parser network, bounded scratch, CPU, memory and process count, and bounded scheduling. Verify that the installed Bubblewrap profile works on the target host. Docker was unavailable in this run, so the existing Compose configuration was inspected only.
- [ ] Re-run the synthetic end-to-end suite in that target, including auth and revocation, connection interruption, audit rollback, workers, expiry, and authorized download.
- [ ] After approval, explicitly inject the approved repository, storage and scheduler. Enable the document flag and binary capability only for the approved loopback deployment. Keep publication and course changes disabled.

## Reproduction and limitations

For component and composition verification, use a disposable loopback PostgreSQL 16 instance, a non-root Linux account with Bubblewrap, and the backend test dependencies. Set `MEDTWIN_DOCUMENT_TEST_DATABASE_URL` to its loopback DSN and `MEDTWIN_DOCUMENT_LINUX_DEPLOYMENT_TEST=1`. Run `python -m pytest backend/tests/test_document_deployment.py backend/tests/test_document_postgres.py -q -rs`. Run the CPU, memory, timeout and storage probes with `PYTHONPATH=backend:. python backend/tests/document_linux_probe.py -v` under the same account and opt-in flag. The composed tests use actual workspace session, assignment and audit queries; the tests seed synthetic sessions rather than exercise browser login. HTTP is exercised through ASGI with a loopback peer. No public listener is used.

Live OCR, encrypted target storage, production scheduler deployment and approved-schema verification remain pending. The tested target isolation properties apply to the synthetic WSL environment and need repeat verification in the intended Docker or Linux service deployment.

| Run | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Backend and Digital Twin on Windows, with disposable PostgreSQL 16.13 | 149 | 0 | 8 | 35 |
| Authenticated PostgreSQL workspace, separate run | 3 | 0 | 0 | 23 |
| WSL Linux composition and PostgreSQL document tests | 12 | 0 | 0 | 116 |
| Non-root Linux storage and isolated-worker probes | 5 | 0 | 0 | 0 |

Windows skipped four Linux-only composition cases and three authenticated workspace cases, all verified in the separate runs, plus one Torch check because Torch was unavailable. The WSL probe used Python 3.14.4 and Bubblewrap 0.11.1. The WSL composition used the installed Linux dependency versions, including FastAPI 0.115.0, Starlette 0.38.6, pypdf 7.2.0 and psycopg 3.3.9. It did not exercise the Docker image dependency resolution.
