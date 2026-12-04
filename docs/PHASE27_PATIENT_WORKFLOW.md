# Phase 27 patient workflow

The browser used the administrator session to create the synthetic patient and a separate negative-control patient via `POST /patients` (201). Body: `display_name`, `age`, optional `sex` and `notes`. The server generated each ID. The administrator used `PATCH /patients/{id}` (200) and `PUT /auth/patients/{id}/assignments` with `{username,allowed:true}` (200). The assigned clinician could select and retrieve the patient. Demographic edits remain administrator-only. The clinician received 403 for the other patient on the legacy route and 404 for out-of-scope v2 evidence/documents.

The missing ownership grant reproduced under four distinct roles. The fix grants the workspace only `SELECT (patient_id)` to check ownership. The role regression checks that `public_id` remains inaccessible under this grant.

A separately started loopback FastAPI process connected to the same disposable database and private storage. With a fresh clinician login, it retrieved the updated demographics, committed glucose observation and reconciled medication. That verifies persistence across processes. The original process remained available during this check.

