# Phase 24 backend baseline

## Environment

- PostgreSQL: 16.16, isolated disposable cluster, loopback port 55450.
- Python: 3.12.10 from `/usr/local/share/medtwinai-phase19-ocr312`.
- Test database: `medtwin_phase24`; no real patient data.
- Test profile: `MEDTWIN_AUTH=0`, `MEDTWIN_LOCAL_DEVELOPMENT=1`,
  `MEDTWIN_STORAGE=json`, with `MEDTWIN_DOCUMENT_TEST_DATABASE_URL` pointed at the disposable loopback database.

The existing backend environment was not modified. The test URL was
`postgresql+psycopg://abinr@127.0.0.1:55450/medtwin_phase24`.

## Pre-change result

Command: `pytest -q backend/tests`

**436 passed, 0 failed, 15 skipped, 2,535 warnings in 192.32 seconds.**

This matches the latest documented Phase 23 regression. Warnings include pre-existing dependency and metric warnings;
they were not suppressed. Exact output was retained in the session tool output, not committed to the repository.

## Cluster lifecycle

The disposable cluster was initialized under `/tmp/medtwin-phase24-pgdata` and started with its socket in `/tmp`
because the non-root WSL user cannot write under `/var/run/postgresql`. It must be stopped before task completion;
the unrelated system PostgreSQL service must not be changed.
