# Phase 23 backend and safety regression

All PostgreSQL runs used the disposable loopback-only PostgreSQL 16.16 cluster at port 55450 and synthetic test identities.

| Suite | Result |
|---|---:|
| Final full backend regression | 436 passed, 0 failed, 15 skipped; 2,535 warnings; 196.18 s |
| Authenticated workspace + patient access + live OCR | 6 passed |
| Phase 18 integrated synthetic workflow | 2 passed |
| Security + deployment readiness + model readiness, local-development profile | 51 passed |

The live OCR test exercised clinician correction and publication and verified a prescription-derived candidate did not become an active medication course. The integrated workflow verified evidence provenance, patient scoping and model-readiness reporting without changing the saved Twin or creating a legacy prediction row.

The security/readiness selection was first invoked with authenticated mode, which is not the profile assumed by several local-development tests; 5 tests failed with 401 responses or local-state assumptions. Re-running the same selection with the test-required `MEDTWIN_AUTH=0`, `MEDTWIN_LOCAL_DEVELOPMENT=1`, `MEDTWIN_STORAGE=json` profile produced 51 passes. This was an environment mismatch, not a code edit or a suppressed failure.

No audit immutability rule or production capability flag was weakened. Existing warning volume and deprecation messages remain outside Phase 23 scope. The full regression run predates only documentation and standalone audit-script work; no backend runtime source changed in Phase 23.
