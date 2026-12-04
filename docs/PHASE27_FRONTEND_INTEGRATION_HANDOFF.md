# Phase 27 frontend integration handoff

Use the existing `apiFetch` helper from `frontend/app/workspace-session.tsx`. Run the workspace and API on the same loopback hostname over HTTPS, with the frontend origin on the backend allowlist. Capture the live OpenAPI from the enabled synthetic profile. The v2 routes can be absent when that profile is disabled.

| Frontend change for teammate | API contract |
| --- | --- |
| Add administrator patient form and assignment controls to `frontend/app/page.tsx` | `POST /patients` with `{display_name,age,sex?,notes?}` returns the generated `patient_id` in the profile. `PATCH /patients/{id}` accepts changed demographics only. `PUT /auth/patients/{id}/assignments` takes `{username,allowed}`. Keep writes behind the administrator UI. |
| Add a patient document panel under `frontend/app/` | `POST /v2/patients/{id}/documents`: multipart `kind` and `file`, UUID `Idempotency-Key`. The response contains the document ID, status, received and expiry times, predecessor and sanitized failure. Safely retry with the same key. |
| Add extraction status and review in the document panel | From the document URL, `POST /extraction`, then `POST /extraction/run` for the isolated local workflow. Use `GET /candidates?limit=50&cursor=…` and follow `next_cursor`. Read proposed values, method, anchors, parser version and uncertainty. `POST /reviews` needs an idempotency key and `{candidate_id,expected_revision,decision,note?,corrected?}`. The server supplies reviewer identity. Refresh on stale revision. |
| Add a separate publication control to the review panel | With the isolated publication profile and an eligible reviewed lab, `POST /reviews/{review_id}/publication` returns the committed receipt. Keep review and publication separate. Medication findings cannot be published to active courses. |
| Add imaging metadata link controls | `POST /v2/patients/{id}/medical-files` with multipart `category,file` returns `{file,duplicate}`. On the report document, `GET /scan-associations` returns proposals and history. `POST /scan-associations/reviews` needs UUID idempotency key and `{study_uid,expected_revision,decision,note,corrected_study_date?}`. Label confirmed results as metadata linkage. |
| Add manual history and evidence components from `frontend/app/page.tsx` | `POST /patients/{id}/medical-history/entries` takes `{event_id,occurred_at,title,details,corrects_event_id?}`. The discriminated medication detail accepts `name,dose,route,frequency,starts_at,ends_at,status,prescriber,reported_source`. Preserve the event UUID on replay. Read `GET /v2/patients/{id}/longitudinal-evidence` and separate source types and current IDs. |
| Add a v2 report view and synthetic JSON export | `GET /v2/patients/{id}/clinician-report` adds `medication_reconciliation`, `medication_safety`, `research_model_readiness`, `reviewed_radiology_statements`, gaps, conflicts and limitations to longitudinal evidence. Keep the existing summary exports separate. |
| Extend the researcher view in `frontend/app/workspace-session.tsx` | `GET /research/models` returns `models` and `unavailable_tasks`. Use per-model `task_id`, `version`, `artifact_status`, `input_schema` and `inference_available`. Keep predictions separate from chart evidence. |

```ts
const input = new FormData();
input.set("kind", "lab_report");
input.set("file", syntheticFile);
await apiFetch(`${apiUrl}/v2/patients/${encodeURIComponent(patientId)}/documents`, {
  method: "POST",
  headers: { "Idempotency-Key": uploadKey },
  body: input,
});
```

Let the browser set multipart boundaries. Clinical routes require assignment as well as the session. Handle 401 by clearing session-dependent UI, 403 by denying the role or origin, 404 as missing or outside scope, 409 by reloading the resource before review, 410 for expired resources/cursors, 413 for bounds, 415 for media type, 422 for validation, 429 for throttling and 503 for disabled/unavailable operations. Display the sanitized `error.code` and support reference where supplied. Older endpoints can return FastAPI `detail`. Avoid logging uploaded content or API bodies.

Teammate decisions include the review/evidence navigation, the exact v2 report export UI, and accessible source-anchor display. Backend follow-up is to version explicit response models for the consolidated evidence/report views before frontend schema generation. See [frontend audit](PHASE27_FRONTEND_CONTRACT_AUDIT.md).
