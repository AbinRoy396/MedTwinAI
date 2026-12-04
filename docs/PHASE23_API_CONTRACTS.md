# Phase 23 active API contract audit

## Generated surface

[phase23_api_contract_audit.py](../scripts/phase23_api_contract_audit.py) generated an OpenAPI inventory from the currently loaded `app.main:app` with `MEDTWIN_DOCUMENT_API` unset. The resulting schema contains **77 paths and 83 operations**. The full local snapshot is outside Git at `D:\MedTwinAI-phase23\metrics\phase23_openapi.json`.

The workspace is protected by a global `workspace.authorize` dependency and cookie session named `medtwin_session`. OpenAPI emits no `securitySchemes` or operation-level `security` entries for this custom cookie workflow; a missing OpenAPI security declaration does not mean endpoints are anonymous. `/auth/login` sets an HTTP-only, `SameSite=Strict` cookie, secure by default, with an eight-hour lifetime. Browser clients must send credentials and use an explicit configured origin.

## Mounted and unmounted capabilities

- Existing workspace, patient-owned access/notification, patient history, Digital Twin, medication-context and legacy prediction routes are in the loaded API schema.
- Legacy `/predict/*`, `/analyze/ecg`, `/analyze/chest-xray`, and `/predict/multimodal` contracts remain present. Responses label real-data model releases as unvalidated and require clinician review; stroke and sepsis responses identify synthetic demos. These legacy routes are not Phase 22 artifacts and must not be presented as clinically validated.
- `MEDTWIN_DOCUMENT_API` was unset. Secure document and medical-file route definitions are therefore **not active** in the loaded API. The Phase 18 integration test mounts selected isolated routers in a synthetic test app only.
- `/v2/patients/{patient_id}/longitudinal-evidence`, `/clinician-report`, `/research/heart-benchmark` and scan-association routes are not mounted in the current app. No new research endpoint was integrated in Phase 23.
- `clinical_api_adapter.py` is an unmounted adapter, not an HTTP API. The heart benchmark's seven-feature request/response contract in `heart_benchmark_routes.py` is test-app-only.

The deployment preflight rejects nonzero `MEDTWIN_DOCUMENT_API`, `MEDTWIN_DOCUMENT_WORKER`, `MEDTWIN_CLINICAL_PUBLICATION`, `MEDTWIN_AUTOMATIC_TWIN_UPDATES`, or `MEDTWIN_DOCUMENT_MEDICATION_MUTATIONS` flags. Phase 23 did not change those gates. This is separate from the existing legacy prediction routes, which remain mounted.

## Integration boundary

Before any frontend wiring, the backend owner must explicitly approve and mount the service-backed routers, document request/response schemas, cookie security declaration, binary upload limits, error codes, review workflow and supported unavailable-model states. Do not infer a live endpoint from a Python module or test-app route.
