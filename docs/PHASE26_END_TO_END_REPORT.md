# Phase 26 synthetic end-to-end verification

| Stage | HTTP behavior exercised | Result |
| --- | --- | --- |
| Login | POST /auth/login | New synthetic assigned clinician authenticated. HttpOnly workspace cookie verified. |
| Prepared patient | Scope for synthetic-a | Seeded in the disposable fixture. Separate workspace suite verifies patient management and manual entry endpoints. |
| PDF upload | POST /v2/patients/synthetic-a/documents | 202 with UUID; private POSIX storage |
| Queue and extraction | POST document-relative /extraction and /extraction/run | 202 then 200 with review_required, actual sandboxed OCR |
| Candidate | GET document-relative /candidates | Candidate carried OCR-unverified flag |
| Review | POST document-relative /reviews | Direct accept returned 422. Explicit correction returned 201. |
| Publication | POST document-relative /reviews/{review_id}/publication | 200 with committed lab receipt |
| Longitudinal evidence | GET /v2/patients/synthetic-a/longitudinal-evidence | 200 with corrected value 89 |
| Clinician report | GET /v2/patients/synthetic-a/clinician-report | In composed contract test 200 with scoped patient and medication safety. Cross-patient 404 and unauthenticated 401. |
| Research | GET /research/models, POST /research/inference/{model_id} | Seven entries, disabled and unauthorized requests rejected. Separately opted-in synthetic stroke inference returned the expected score and created no chart predictions. |
| Logout | POST /auth/logout | 200 followed by 401 against longitudinal evidence |
| PostgreSQL role boundaries | Existing Phase 9 restricted-role test | Projection writes and audit insertion denied for projection role. The configured profile uses a separate workspace audit transaction. |

Primary WSL test is `test_composed_workflow_real_ocr_correction_and_publication`. The other rows correspond to `test_local_workflow_composes_scoped_http_routes`, the two research HTTP tests and the restricted-role suite. Tests issue HTTP through the ASGI application with loopback and HTTPS represented in the test client. They did not start a public HTTP listener or verify real TLS certificates.

The Phase 26 single workflow does not include new patient creation, imaging association, or adding a medication course. These have existing scoped tests and the local profile mounts the existing association routes. Clinical report read and review were exercised in separate tests. Production deployment approval, real-user browser testing, representative OCR evaluation and the full deployment configuration remain outside the observed test.

Separate configured-app evidence: disposable WSL PostgreSQL roles and private storage exercised real startup and authenticated report, PDF upload, OCR, correction, publication, and read-only evidence retrieval. The configured app was verified in addition to the isolated test router.
