# Phase 2C.3A clinical integration and deployment readiness

> Historical phase report. Phase 9 replaced the disposable clinical DDL with [versioned migrations](phase-9a-postgresql-migrations.md).

The synthetic pathway runs from document upload through extraction and clinician review to an atomically committed lab event, a verified receipt, the read-only history projection and a read-only Digital Twin input candidate. The test app mounts the existing document routes on an isolated ASGI harness with a loopback peer. Publication is invoked directly by the test. The application has no publication route, scheduler or new activation wiring.

## Integration and reliability evidence

- The end-to-end case checks quarantine, persisted extraction, authorized review, no history before commit, exact retry, matching receipt and provenance, and no clinical text or private storage reference in the projected history. It exercises authorized download and denies cross-patient, researcher and expired-session downloads.
- The recovery case terminates the in-flight PostgreSQL backend after event, provenance, receipt and audit inserts but before commit. A new connection observes no partial writes. The same proposal then commits and replays with a single receipt. This verifies a lost database connection and transaction rollback, not a cluster restart or replication failover.
- The existing PostgreSQL cases cover stale candidate revisions, a revocation racing publication, exact concurrent retries, competing corrections, history conflicts, corrupt receipts, and backdated writes during pagination. Database state assertions cover unchanged Twin snapshots, medication lists and predictions.
- The publication snapshot boundary now maps SQLAlchemy errors to `publication_unavailable` after rollback. Callers receive no SQL text, bindings or driver message. Target deployments must also keep SQL parameter logging and raw exception tracebacks out of clinical logs.

## Pilot measurements

One Windows loopback PostgreSQL 16.13 run used **12 synthetic patients, 36 PDFs and 216 committed events**. Each patient had 16 dated lab observations spanning January to July 2025 and two linked corrections to one observation. All documents went through real PDF parsing, review and transactional publication. The workload timed internal service calls with a monotonic clock. P95 uses the nearest rank. No timing limits are asserted by the tests.

| Operation | Samples | P50 ms | P95 ms | Max ms |
| --- | ---: | ---: | ---: | ---: |
| Publication transaction, from request to committed receipt | 216 | 7.131 | 14.387 | 20.164 |
| Exact publication replay | 12 | 4.345 | 7.500 | 7.500 |
| Current Twin candidate from a three-event correction chain | 12 | 9.448 | 53.813 | 53.813 |
| History page, serial, four events per page | 60 | 6.608 | 13.347 | 26.133 |
| History page, four concurrent readers | 120 | 17.751 | 37.320 | 216.887 |

The seed and publication phase took 18.563 seconds. Four readers completed 24 patient traversals and 120 pages in 0.716 seconds with no missing or repeated events per traversal. One PostgreSQL `EXPLAIN (ANALYZE, BUFFERS)` of the first-page SQL after `ANALYZE` reported 3.308 ms planning and 0.397 ms execution. It used the publication watermark index and the receipt, review and candidate primary-key indexes. That SQL timing omits service-level authorization, receipt verification and correction traversal. These measurements describe one small local run and do not establish a production service level.

Reproduce using `MEDTWIN_DOCUMENT_TEST_DATABASE_URL` pointing to an explicit disposable loopback PostgreSQL 16 server. Run `python -m pytest backend/tests/test_clinical_pathway_postgres.py -q -s` and record the `CLINICAL_PILOT_METRICS` line. The fixture creates and drops a random schema. It is separate from the database migration runner.

## Test results

| Run | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Backend and Digital Twin, with PostgreSQL document, publication, projection and pathway tests | 200 | 0 | 8 | 35 |
| Authenticated PostgreSQL workspace | 3 | 0 | 0 | 23 |
| Non-root WSL composed workflow and PostgreSQL interruption test | 6 | 0 | 0 | 141 |
| Non-root WSL storage and isolated-worker probes | 5 | 0 | 0 | 0 |

The eight full-suite skips were four Linux-only document composition tests, three authenticated workspace tests, and one Torch test. The Linux and workspace cases passed in their separate runs. The WSL composition run deselected the pilot benchmark, which ran on Windows. Torch was unavailable. The WSL worker probes passed for private storage permissions, simulated disk-full handling, CPU and memory limits, and timeouts. The composed run exercised the network-denied parser. Target Docker, encrypted volumes, effective deployment roles, live OCR and production-scale performance remain unverified.

## Database owner migration handoff

Apply the document and publication schema contracts through owner-approved migrations. The [document fixture](../backend/migrations/006_clinical_documents.sql) and [publication fixture](../backend/migrations/007_clinical_publication.sql) specify the tested keys and column shapes. No production migrations have been changed.

| Area | Required contract |
| --- | --- |
| Publication watermark | `publication_seq bigint GENERATED ALWAYS AS IDENTITY (NO CYCLE CACHE 1)`, unique. Allocate under the existing exclusive patient lock and commit event, provenance and receipt together. Hold the matching shared patient lock when reading a watermark. Do not reset, reuse or cache ranges of sequence values. Append-only rows must remain stable for the five-minute cursor lifetime. |
| Clinical date precision | Mutually exclusive `effective_day date` and `effective_instant timestamptz`. Verify the persisted reviewed finding and receipt before backfilling. Preserve the offset in the payload. Keep invalid or undated records outside the published projection. UTC midnight for day-precision timestamps is a sort convention only. |
| Identity and correction lineage | Primary key `(patient_id,event_id)`, unique publication per scoped review, one successor per scoped predecessor, and an FK on `(patient_id,corrects_event_id,lab_code)`. Bind receipt revision, publication time and review ID to the corresponding event and provenance rows. Preserve each correction as an append. |
| Legacy records | Do not map display IDs, row numbers or derived value hashes to committed events. A future mapping needs immutable source identity and version, patient scope and explicit clinician adjudication. Until then, ambiguous legacy references remain unresolved and excluded from automatic Twin eligibility. |
| Read and write indexes | Keep `(patient_id,publication_seq)`, `(patient_id,(COALESCE(effective_instant,effective_day::timestamp AT TIME ZONE 'UTC','infinity'::timestamptz)),event_id)`, scoped predecessor uniqueness, and the scoped receipt/review/candidate keys. Review a candidate index `(patient_id,lab_code,event_id)` using larger conflict-query plans. Index scheduler claims and expiry using the actual target query plans. |

Approve separate reader, workflow writer, scheduler and maintenance privileges. Projection needs scoped reads and the access required by the existing lock queries. The publication writer needs scoped inserts on event, provenance, receipt and audit tables and access to the existing session, assignment and document locks. Verify those effective permissions with target roles. The test database owner account does not establish production least privilege. Keep schema ownership, retention and purge operations separate from routine service roles.

## Deployment decision

Keep the gates disabled until the database teammate approves and applies the migrations and grants, operations provisions encrypted original-document storage and backups with managed volume keys and separate storage-reference and cursor HMAC keys, and the intended deployment passes the synthetic workflow. Verify disk quota, database transport encryption, key rotation, retention, restore, and bounded recovery from expired worker leases. The test recovery does not validate a scheduler operating continuously in the target.

Docker was unavailable. The existing Compose file uses loopback port publishing, a non-root backend image, a read-only backend filesystem and a temp mount. That configuration review does not verify the runtime or provision encrypted document storage. The non-root WSL tests verify a separate Linux environment and do not authorize production feature activation.

The next phase is target migration and least-privilege verification, followed by an approved deployment rehearsal and a separately authorized read-only history integration. Keep Twin mutations and medication courses out of this rollout.
