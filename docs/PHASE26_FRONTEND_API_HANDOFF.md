# Phase 26 frontend API handoff

Use the workspace cookie and `credentials: "include"`. Keep the existing CORS and allowed Origin configuration. The local profile works on loopback, with an assigned clinician for clinical evidence and researcher role for research APIs. It is intended for synthetic research. Treat endpoint absence and unavailable responses distinctly.

| Method and route | State | Contract |
| --- | --- | --- |
| POST /auth/login, POST /auth/logout, GET /auth/session | READY | Existing username/password inputs and HttpOnly session cookie. Logout invalidates the cookie server-side. |
| GET /patients, GET /patients/{patient_id}, GET /patients/{patient_id}/medical-history | READY | Existing patient workspace contracts and patient scoping. |
| POST /v2/patients/{patient_id}/documents | READY_WITH_FLAG | Existing multipart file/kind and UUID Idempotency-Key, returns document ID/status. |
| POST document-relative /extraction | READY_WITH_FLAG | No body. Returns queued state for the explicitly selected registered document. |
| POST document-relative /extraction/run | READY_WITH_FLAG | No body. One queued extraction attempt. Example response `{"status":"review_required"}`. |
| GET document-relative /candidates, /candidates/{candidate_id}, /extraction/text | READY_WITH_FLAG | Existing source text, draft candidates, revision and provenance. |
| POST document-relative /reviews | READY_WITH_FLAG | Existing request candidate_id, expected_revision, decision, note and corrected fields, UUID Idempotency-Key. |
| POST document-relative /reviews/{review_id}/publication | READY_WITH_FLAG | Separate local publisher configuration. Result is a durable receipt for eligible reviewed labs. |
| GET /v2/patients/{patient_id}/longitudinal-evidence, /clinician-report | READY_WITH_FLAG | Committed lab timeline and review/correction provenance. Report also surfaces medication reconciliation and limits. |
| Medical-file ingestion and scan association | READY_WITH_FLAG | Reused Phase 12 and 14 contracts under the local document profile. |
| GET /research/models, GET /research/models/{model_id} | RESEARCH_ONLY | Readiness, limits, pinned hashes and returned input JSON Schema. |
| POST /research/inference/{model_id} | RESEARCH_ONLY | Requires separate inference and artifact trust enables, plus verified checkpoint and exact modality. |
| Incident stroke prediction, autonomous alerts or prescriptions | BLOCKED | No endpoint or action. |

Research example request for `POST /research/inference/stroke_status_research_v1`:

```json
{"modality":"nhanes_cross_sectional","inputs":{"RIDAGEYR":55,"BMXBMI":25.0,"RIAGENDR":1,"BPQ020":2}}
```

Verified response fields are `model_id`, `task`, `version`, `score`, `threshold`, `positive_class`, `research_only`, `calibration_status`, `clinical_validation`, `artifact_status` and `limitation`. The example score is 0.2902394357 at threshold 0.6898679783, with task `prior_stroke_status_classification`. Render it separately from clinical evidence. Reject unsupported or missing modalities rather than inventing input values.

Expect sanitized `error.code` plus `error.request_id`. Missing session 401, wrong role/origin 403, patient/file out of scope 404, unsupported media type 415, malformed model input 422, size 413, busy 429, disabled or unavailable research 503, and prediction timeout 504. Existing document statuses include queue, ready, stale and review conflict. Global profile flags default to disabled; the routes may be absent entirely. Existing upload and approval examples remain in [the project handoff](FRONTEND_API_HANDOFF.md).

Deployment configuration and operation boundaries are in [route integration](PHASE26_ROUTE_INTEGRATION.md). No new frontend implementation was performed.
