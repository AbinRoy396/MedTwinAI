# Phase 22 backend stability and test results

## Authenticated PostgreSQL cleanup failure

The prior Phase 21 authenticated run had 2 passes and 1 failure in `test_concurrent_postgres_writers_preserve_independent_timeline_changes`. Its cleanup issued a direct `DELETE` on the synthetic patient. Migration 012 defines the patient foreign key on immutable access events with `ON DELETE SET NULL`; the resulting event update is rejected by the immutable audit trigger. The delete therefore failed for a reason consistent with the audit contract.

The test now uses the existing `postgres_schema` fixture, applies migrations to that disposable schema, and points the imported `database`, `postgres_store`, and `workspace` engine references at the fixture engine. The test no longer deletes its synthetic patient; the fixture drops the isolated schema after the test. This fixes test isolation without weakening patient authorization, foreign-key behavior or immutable audit records.

## Phase 22 validation

| Suite | Environment | Result |
|---|---|---|
| Complete backend tests | Non-root WSL user `abinr`; Python 3.12.10; disposable PostgreSQL 16.16; loopback port 55449; isolated test schemas | **436 passed, 0 failed, 15 skipped, 2,535 warnings**, 202.57 s |
| Authenticated workspace test module | Same disposable PostgreSQL; authenticated mode | **3 passed, 0 failed**, 179 warnings |
| Phase 20 patient-owned access tests | Same disposable PostgreSQL; authenticated mode | **2 passed, 0 failed**, 179 warnings |
| Phase 22 research tests | Existing WSL Python 3.12.10 environment with pandas/scikit-learn/joblib | **2 passed, 0 failed**, 18 warnings |
| Python syntax / Pylance diagnostics | `phase22_tabular.py`, `test_phase22_research.py`, and changed `test_workspace.py` | No syntax errors or Pylance diagnostics |

The full backend run includes the two new Phase 22 research tests. Warning counts are reported as emitted; no tests were weakened or skipped to obtain these results. The authenticated runs were separate because the full regression intentionally uses the unauthenticated synthetic profile.

The temporary PostgreSQL 16.16 cluster listened only on `127.0.0.1:55449`, used a disposable database and per-test schemas, and ran as non-root `abinr`. It was stopped after testing; its dedicated data and socket directories were removed. The existing system PostgreSQL service was not used or modified.

No backend production source, migration, authorization rule, audit trigger or clinical activation gate changed in Phase 22. The only backend test change is in [test_workspace.py](../backend/tests/test_workspace.py); Phase 22 experiment coverage is in [test_phase22_research.py](../backend/tests/test_phase22_research.py).
