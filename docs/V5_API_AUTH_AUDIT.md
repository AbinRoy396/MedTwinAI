# V5 API authorization and reliability audit

Scope: synthetic research workspace. This is an engineering acceptance record, not clinical or regulatory approval.

| Original phase | Acceptance evidence | Result |
| --- | --- | --- |
| 4.74 | Auth and ownership: `test_workspace.py`, `test_v11_grants.py`, and `test_v5_authorization_matrix.py`; input and file limits: `test_api.py`, `test_document_deployment.py`, `test_v5_service.py`; rate admission, invalid worker output and redaction: `test_v5_service.py`; retention and rollback: `backend/tests/retention.sql` and hosted migration jobs. | Engineering checks passed. |
| 5.5 | Synthetic audit-insert failure rolls back a review; assignment and grant changes during a read deny output; malformed worker replies and stalled subprocess timeout reject safely. | Controlled failures passed. |
| 5.38 | A blocked worker denies a concurrent request; timeout releases the execution lock; a subsequent request succeeds. The worker is a synthetic fixture. | Regression passed. |
| 5.41 | All mounted routes are enumerated for signed-out policy and exercised through ASGI. Every patient-scoped clinician allowlist entry is checked against doctor grant policy; every optional document-route policy is checked for clinician, doctor, patient, researcher and administrator. Seven high-risk saved-research routes have explicit five-role matrix cases. | Engineering route audit passed. |

The audit corrected `/digital-twin/{patient_id}/export` from amendment scope to `records:read`. It also confirms that saved-prediction explanation has no doctor grant scope and remains unavailable to that role. Experimental encounter revisions, evidence, representations, snapshots and exports use patient-scoped authorizations. Authenticated PostgreSQL tests exercise cross-patient denial, clinician assignment withdrawal and restoration, doctor grant revocation and expiry, and session logout.

An empty malformed POST may return HTTP 422 before the authorization dependency runs. The ASGI sweep accepts that contract-validation response only for non-GET requests and rejects success on every signed-out private route. Direct policy tests verify HTTP 401 for signed-out requests. The 422 response exposes no saved record. This behavior is recorded as a residual error-ordering limitation, not a bypass.

Observed local verification: 120 focused Windows passes, one authenticated-only skip; 49 disposable WSL PostgreSQL authenticated passes, zero skips. The full hosted regression for this audit is recorded in `docs/V5_TEST_RESULTS.md` after its workflow completes. No restricted data or patient record was used.
