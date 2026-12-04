# Phase 24 frontend handoff

No frontend source was modified. Do not wire test-only routers or infer API availability from Python modules.

## Authenticated current API

Authenticated-mode OpenAPI: 77 paths, 83 operations. Protected operations now declare
`WorkspaceSessionCookie`, an API-key cookie named `medtwin_session`. Login, session inspection, registration, and
health remain public. Logout is protected. Browser clients need credentialed requests and the configured allowed
origin. The scheme does not convey role or patient authorization; the backend continues to enforce those rules.

## Not currently callable

Document upload/review, medical-file ingestion, scan association, longitudinal evidence, unified clinician report,
and isolated heart benchmark are not in the ordinary app schema. They require feature/service configuration and
remain unmounted. The five Phase 22 checkpoints are metadata-only, offline, and have no response schema or endpoint.
No new research endpoint was integrated. Legacy prediction/image routes are not aliases for those artifacts and
must retain their existing research/demo warnings.

For already mounted legacy request and response schemas, use this file's earlier Phase 9–23 sections and the live
OpenAPI contract. Do not display synthetic sepsis/stroke estimators as real predictions or unreviewed OCR as
verified evidence. See [Phase 24 API contract audit](PHASE24_API_CONTRACT_AUDIT.md).
