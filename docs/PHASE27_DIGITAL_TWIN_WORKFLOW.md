# Phase 27 digital twin workflow

`GET /v2/patients/{id}/longitudinal-evidence` returned the committed corrected glucose value, review provenance, manual medication history and confirmed imaging metadata in one scoped read. The API separates historical and current event IDs, with timestamps, trends and correction history. A replayed publication produced one lab row in that patient’s evidence. This is a read-only longitudinal projection; no model forecast or treatment effect was invoked.

