# Phase 27 frontend contract audit

| Current frontend action | Current HTTP contract | Result or gap |
| --- | --- | --- |
| Login, refresh and logout in `frontend/app/workspace-session.tsx` | `POST /auth/login` with username/password, `GET /auth/session`, `POST /auth/logout`; session cookie | Compatible with explicit HTTPS API base and CORS |
| Patient list and selection in `frontend/app/page.tsx` | `GET /patients`, legacy `GET /digital-twin/{id}` and `/summary` | List and real patient selection tested; these are legacy views |
| Existing import in `page.tsx` | `POST /ehr/import` with legacy import schema | Existing administrator UI; Phase 27 patient creation used `POST /patients` through browser fetch |
| Medication in `frontend/app/medication-check.tsx` | Legacy `/digital-twin/{id}/medications/context`, `/checks`, allergy endpoints | Existing medication safety workspace; no manual medication/reconciliation view for the new evidence workflow |
| Reports in `page.tsx` | Legacy Digital Twin summary exports | Separate from new `GET /v2/patients/{id}/clinician-report` |
| Research in `workspace-session.tsx` | `GET /auth/research/patients` and `/{research_id}` | Consent-scoped research page exists; seven-model catalogue has no UI |
| PDF upload/OCR, candidate review, publication and imaging associations | Local document profile `/v2/patients/{id}/…` | Backend available in isolated profile; no corresponding UI in current source |

Fetch already uses `credentials: "include"`. Preserve actual Origin and allowed frontend CORS. The development default API URL is HTTP; set the HTTPS URL explicitly before startup. See the [teammate handoff](PHASE27_FRONTEND_INTEGRATION_HANDOFF.md) for contract details and changes.

The enabled synthetic profile advertised 101 paths in its live OpenAPI. The consolidated longitudinal and report views have no declared typed response model. The legacy prediction routes remain in OpenAPI and have a different scope from the isolated research catalogue.

