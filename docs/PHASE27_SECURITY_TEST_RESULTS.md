# Phase 27 security verification

| Check | Observed result |
| --- | --- |
| Chromium trust and cookie flags | TLS 1.3, expected issuer on both services, Secure/HttpOnly/SameSite=Strict session |
| Invalid credentials and missing session | 401 |
| Logout and stale cookie replay | Reusing the old cookie still returned 401 |
| Real browser expiration | A controlled database expiry caused 401 and refresh returned the actual sign-in form |
| Origin / CSRF | Authenticated POST with disallowed Origin returned 403; an alternate-origin browser fetch was blocked |
| Patient isolation and role separation | Unassigned legacy patient route 403, v2 report, document and scan association 404, researcher on clinical route 403, clinician on model catalogue 403 |
| Validation and error hygiene | Missing patient fields 422 with no raw input in errors; incorrect PDF signature 415 `format_mismatch`; missing medication name, numeric dose and inverted dates 422 |
| Document replay and stale review | Same upload key returned the same document; stale review 409 |
| Publication and audit | One committed lab event and one receipt after retry; one `clinical_publication` audit entry, zero chart predictions |
| Audit immutability | Workspace, worker, publisher and projection roles had no UPDATE, DELETE or TRUNCATE privilege on either audit table |
| Research and clinical safeguards | Seven checksum-verified catalogue entries, live research scoring disabled, no automatic publication or chart prediction invoked |

Actual audited operations included the publication and the authorized read-only longitudinal and report requests. Linux deployment/container isolation tests were skipped in the Windows suite. The real non-root WSL OCR run verifies local OCR behavior and the review boundary. It does not verify a production container or production storage. General operational limits remain documented in the [final report](PHASE27_FINAL_IMPLEMENTATION_REPORT.md).
