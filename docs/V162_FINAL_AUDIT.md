# v1.6.2 Final Audit

## Verdict: PARTIAL — validation failures and blockers remain

PASS 14; FAIL 5; BLOCKED 9 of 28. PASS coverage 50.0%; 19/28 were evaluated. 4 new external evaluations include 4 performance FAILs.

| Measure | Result |
|---|---:|
| Persisted model instances | 28 |
| Previously PASS | 14 |
| New external evaluations | 4 (4 performance FAIL) |
| PASS after this audit | 14 |
| FAIL | 5 |
| BLOCKED | 9 |
| PASS coverage | 50.0% |
| New historical holdouts reproduced | 1 (heart replay is contaminated and FAIL) |
| Insufficient clinical evidence | 28 |
| Backend software tests | 625 passed, 0 failed, 119 skipped |
| Frontend production build | PASS |
| TypeScript check | PASS |
| Browser E2E | 7 passed, 0 failed, 3 skipped |
| PostgreSQL integration | NOT RUN; Docker unavailable, DB tests skipped |

The complete metric table is in `V162_MODEL_BY_MODEL_RESULTS.md` and `ai/evaluation/v162_all_model_results.csv`. Artifact integrity/loading, predictive evaluation, performance and clinical validation are separate fields in JSON. Software test success does not establish predictive accuracy. This audit does not merge, tag, or release.
