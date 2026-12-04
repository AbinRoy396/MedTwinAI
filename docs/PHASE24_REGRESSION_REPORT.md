# Phase 24 regression report

## Baseline before edits

Fresh PostgreSQL 16.16 WSL run of `pytest -q backend/tests`:
**436 passed, 0 failed, 15 skipped, 2,535 warnings in 192.32 seconds.**

## Focused integration after edits

- `test_clinical_api_contracts.py` plus `test_phase18_master_workflow.py`: **8 passed**.
- Cookie authentication OpenAPI assertion: passed.
- Research metadata registry and cookie-OpenAPI selection: **3 passed**.

## Final post-change full suite

Command: `pytest -q backend/tests` against the same disposable PostgreSQL 16.16 cluster.

**439 passed, 0 failed, 15 skipped, 2,535 warnings in 191.28 seconds.**

The three additional passes are the metadata-only registry test, its fail-closed validation test, and the OpenAPI
cookie-security contract test. No test was weakened or removed.
