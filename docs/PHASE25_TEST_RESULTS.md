# Phase 25 test results

The focused Phase 25 and Phase 24 registry regression run completed with 14 passed, 0 failed, 0 skipped, and 23 warnings. It covers malformed headers, labels and timestamps, causal perturbation invariance, patient ID and exact profile isolation, deterministic splits, validation threshold selection, corrupt or missing artifacts, and separation of offline research from clinical release and HTTP routes.

Fresh-process checkpoint replay verified 12,615 finite ICU hourly scores and 785 stroke-status scores from the frozen holdouts. No patient-level records were emitted in test logs. All API integration records remain synthetic. There is no new HTTP inference route to authorize or expose.

The first full Windows run had 447 passes, three failures, 16 skips, and 39 warnings. All failures were an existing OCR-path fixture using platform-dependent string conversion for POSIX paths. The fixture now normalizes separators without changing any expected path or product behavior. The corrected targeted and final full-run results are below.

| Verified run | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Focused Windows Phase 25 and catalogue | 14 | 0 | 0 | 23 |
| Focused non-root WSL Phase 25 and catalogue | 14 | 0 | 0 | 9 |
| Corrected Windows OCR path assertions | 3 | 0 | 0 | 2 |
| Separate authenticated PostgreSQL 16.13 workspace | 7 | 0 | 0 | 23 |

The authentication run used a fresh loopback database and enabled the separate disposable-schema fixture, so the concurrent-write test ran. The runs overlap.

**Final full backend and Digital Twin regression:** 450 passed, 0 failed, 16 skipped, 39 warnings in 157.02 seconds on Windows with PostgreSQL 16.13. Seven skip cases were run separately in authenticated mode. The remaining skips require opt-in Linux deployment or real OCR, POSIX FIFO behavior, or Torch dependencies in the backend test environment. The Phase 25 WSL focused run is not a substitute for those skipped deployment checks.
