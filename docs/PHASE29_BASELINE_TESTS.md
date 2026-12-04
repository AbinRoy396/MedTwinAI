# Phase 29 baseline backend tests

## Environment

- OS: Ubuntu 22.04.5 LTS under WSL on Windows.
- Python: 3.12.10, `/usr/local/share/medtwinai-phase19-ocr312/bin/python`.
- PostgreSQL: 16.16, fresh disposable cluster/database `medtwin_phase29`, loopback port 55461.
- Test command: `pytest -q backend/tests`.
- Environment selected synthetic JSON workspace mode and directed PostgreSQL integration fixtures to the named
  disposable database. No live/shared/production database was used.

## Baseline result before Phase 29 changes

| Passed | Failed | Skipped | Warnings | Runtime |
|---:|---:|---:|---:|---:|
| 456 | 0 | 23 | 2,536 | 213.66 s (3:33) |

This matches the Phase 28 final count of 456 passed, 0 failed, 23 skipped. The Phase 28 post-change run was faster
(205.29 seconds), while this fresh run's duration is 213.66 seconds; both are successful runs and the variance is
not treated as a regression.

The baseline had no failures. No tests were removed, skipped by Phase 29 configuration, or weakened to obtain this
result. The 23 skips are not counted as passes. Warnings are preserved and reported rather than suppressed.
