# MedTwinAI Phase 8 synthetic clinic pilot

> Historical phase report. The opt-in rehearsal now uses the [Phase 9 migrations and adapters](phase-9d-fullstack-synthetic-pilot.md).

The executable rehearsal is [test_phase8_synthetic_pilot.py](../backend/tests/test_phase8_synthetic_pilot.py).
It uses twelve deterministic synthetic patient identities and one test clinician, fixed consultation dates and
lab fixtures, and stable synthetic idempotency keys. It creates throwaway application state using the existing
disposable database fixtures. Generated session and document identifiers remain opaque and runtime-generated.
No real patient data or production clinical gates are used.

## Prerequisite disposition

| Prerequisite | Status | Evidence |
| --- | --- | --- |
| PostgreSQL 16 disposable test instance and fixture schema | VERIFIED | Loopback PostgreSQL and existing scoped integration fixtures. The test runner refuses a remote or overridden DSN. |
| Database-owner document and publication migrations | BLOCKED | Workspace migration files 001–005 exist. The clinical DDL used by tests is separate and is not approved for deployment. |
| Effective database grants for target roles | BLOCKED | Local capability probes passed. The target clinical locking and grant contract is awaiting approval. |
| Existing Next.js and browser test source | AVAILABLE_NOT_VERIFIED | Source exists. Phase 7A evidence and option contracts remain internal and frontend source has no matching integration. |
| Browser end-to-end integration for Phase 8 | BLOCKED | No approved frontend integration, mounted clinical routes or target schema. No replacement frontend was built. |
| Non-root Linux sandbox and private test storage | VERIFIED | Existing Bubblewrap isolation on non-root WSL and real PostgreSQL, with the suite's temporary private file storage. |
| Docker and target runtime | BLOCKED | Docker CLI and the intended environment were unavailable. No deployment took place. |
| Synthetic secrets and workspace configuration | VERIFIED | Disposable test credentials, loopback scopes and startup checks. |
| Managed production secrets, target TLS and encrypted storage | BLOCKED | Actual role identities, provider evidence and recovery procedures were unavailable. |
| Clinical inference for the rehearsal | NOT_APPLICABLE | All seven readiness contracts remain blocked and inference is prohibited in the rehearsal. |

## Reproduce and clean up

Use a non-root Linux test environment with Bubblewrap at /usr/bin/bwrap, a Python interpreter supported by the
worker sandbox under /usr, repository Python test dependencies, and disposable PostgreSQL 16 listening on loopback.
Point MEDTWIN_DOCUMENT_TEST_DATABASE_URL to that disposable server, and set MEDTWIN_DOCUMENT_LINUX_DEPLOYMENT_TEST=1
for test collection. Run from the repository root:

```sh
python -m pytest backend/tests/test_phase8_synthetic_pilot.py -q -s
```

The existing fixture creates a unique test schema, applies workspace migrations and loads the documented clinical
test DDL there. Fixture teardown drops only that generated schema and closes its private storage handle. Pytest
manages temporary directories. Stop the disposable database after the run. The rehearsal does not require
MEDTWIN_DOCUMENT_API or any production feature flag.

## Workflow coverage and interpretation

The backend rehearsal uses the existing login handler in a test-only ASGI app, internal authorized PDF ingestion
and the isolated parser, clinician review, transactional publication, exact replay, committed observation
projection, and correction-aware state reconstruction. Synthetic consultations are seeded as fixture data. The
authenticated workspace regression separately exercises the existing consultation endpoints. Phase 7A projections
serialize evidence and a clinician-provided comparison. Incomplete trend context, unresolved legacy medication
courses, unavailable safety context and blocked readiness remain visible. No model prediction, treatment ranking,
automatic prescription or chart mutation is authorized by the read paths.

Cross-patient denial, revoked assignment, expired session, publication receipts, exact retry and unchanged Twin
fixtures are asserted. Existing PostgreSQL rollback and audit tests run separately against the same fixture contracts.
This rehearsal supplies software integration evidence only. Scientific validation, approved target database and
worker deployment, encrypted storage and managed secrets, approved frontend/API integration, and clinical
governance remain prerequisites to any real clinical pilot.

## Measured result

Non-root WSL Ubuntu 26.04 used Python 3.13, Bubblewrap 0.11.1 and a disposable loopback PostgreSQL 16 cluster.
The rehearsal passed 1 test, with 0 failures, 0 skips and 6 warnings. It processed 12 synthetic patients and
13 documents into 13 committed publications, including one correction. Exact replay did not add events.
The timed backend loop took 16.811 seconds in this run. The test process took 24.29 seconds including harness
overhead. These are local observations from one run rather than throughput targets or clinical measurements.
The sandbox was enforced for each extraction in the rehearsal.
