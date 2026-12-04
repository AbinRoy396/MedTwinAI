# Phase 10 frontend API handoff

Use the existing [Phase 9 endpoint inventory](frontend-backend-integration-handoff.md) and route schemas.
For this local run the frontend is http://127.0.0.1:3001 and the API is http://127.0.0.1:8001.
Use the same hostname for both origins. The browser must send credentials. Preserve secure cookies and explicit
origin allowlists in approved deployments. The local HTTP profile is for the synthetic loopback environment only.

## Mounted and usable in the current workspace

| Route | Request and response | Access and notes |
| --- | --- | --- |
| POST /auth/login | JSON username and password. Returns username and role and sets session cookie. | Public sign-in with origin and rate checks; handle invalid credentials and throttling. |
| GET /auth/session, POST /auth/logout | No JSON required. Session response includes enabled and user (nullable). Logout clears the workspace session. | Browser must include credentials. Keep account authority on the server. |
| GET /patients, POST /patients | PatientProfile has patient_id, created_at, display_name, age, sex, notes. POST accepts display_name, age, optional sex and notes. | List is assignment-scoped for clinicians; creation requires applicable current workspace authority. |
| GET /patients/{patient_id} | PatientTimeline contains patient and predictions. | Assigned clinician or authorized administrator. Legacy prediction records are separate from verified evidence. |
| GET /patients/{patient_id}/medical-history | List of MedicalHistoryEvent with event_id, occurred_at, recorded_at, source, author, verification_status, correction reference, quality_flags and data. | Scoped read. Provenance and verification are visible. This route has no cursor. |
| POST /patients/{patient_id}/medical-history/consultations and /patient-reports | Stable UUID event_id, timezone-bearing occurred_at, title and optional document/correction references. Consultations add diagnoses and notes. Reports add observation_name, nullable value and unit. Returns MedicalHistoryEvent. | Current clinician scope is enforced. Report authorship and clinician verification are distinct. |
| GET /digital-twin/{patient_id}, /activity, /summary | Existing DigitalTwinTimelineOutput, TwinActivity list and ClinicalSummaryOutput. | Legacy read views. Do not equate them with the committed lab ledger. |
| POST /digital-twin/{patient_id}/vitals and /events | Legacy VitalSignInput or ClinicalEventInput. | Not assigned-clinician allowlisted today. Phase 11 must review permissions and provenance before matching UI calls. |
| GET /digital-twin/{patient_id}/medications/context and POST /digital-twin/{patient_id}/medications/assess | Existing MedicationCheckContext or MedicationAssessmentOutput. Assessment requires medication_name. Keep request and documented context distinct. | A chart assessment does not mutate active medication orders. Review warning and missing-context fields. |
| POST /medications/scenario | Hypothetical MedicationAssessmentInput, separate assessment output. | Label as hypothetical. Preserve explicit context gaps. |
| GET /digital-twin/{patient_id}/export and /medication-summary/export | Legacy export payloads. | Scoped existing reports. The unified verified clinical report remains future work. |

Actual request limits, fields and statuses for mounted routes are available at the live OpenAPI endpoint. Do not expose
synthetic identities or credentials externally. Handle role/session/assignment refusals without displaying private
details. For patient identifiers outside the account's view, do not infer whether an inaccessible chart exists.

## Disabled or unmounted

- Disabled document definitions use the /v2/patients/{patient_id}/documents prefix. Upload is multipart PDF with
  UUID Idempotency-Key. Document status returns ID, kind, state, received/expiry fields, version link and safe failure.
  Candidate listing returns stable IDs, revision, exact source anchors and cursor. Review POST accepts candidate_id,
  expected_revision, decision, optional note and structured correction, with its own Idempotency-Key. The server
  derives the reviewer from the session. Document states include quarantined, queued, extracting, review_required,
  reviewed, rejected, failed and expired. Review acceptance does not itself publish a lab event.
- Unmounted Phase 9 adapters accept PageQuery or bounded JSON EvidenceRequest/ComparisonBody. They return
  ObservationPage, EvidenceSummaryContract or ComparisonContract using explicit allowlists. Proposed medication safety,
  inference and effectiveness can be unavailable. Options retain clinician order, with no rankings or default treatments.
  Clinical responses should show provenance, supersession, unknown timing/specimen/method and check limitations.
- Future image/study, association and unified reports have no HTTP contract yet. Keep study identity, report association,
  algorithm output and clinician review separate. No browser should submit raw scans to the existing PNG/JPEG analyzer
  as a substitute for secure ingestion.

Example synthetic manual report shape for the existing route:

```json
{"event_id":"00000000-0000-0000-0000-000000000051","occurred_at":"2026-01-02T10:00:00Z","title":"Synthetic reported observation","observation_name":"glucose","value":95,"unit":"mg/dL"}
```

For disabled document and unmounted comparison examples see the [existing handoff](frontend-backend-integration-handoff.md).
The current frontend can use the legacy workspace on loopback. The teammate needs contract review and an approved
route mount before wiring document review, verified longitudinal evidence or comparison.

## Phase 11 patient and manual clinical entry

These are the backend source contracts. The currently running local servers use frontend port 3001 and backend
port 8001. Restart the backend in the approved synthetic workspace to load newly mounted routes if it predates this
change. The workspace keeps its same-origin allowlist, session cookie and clinician assignment requirements.

| Method and path | Input | Output and authorization |
| --- | --- | --- |
| GET /patients | Optional q (1–100 characters) and limit (1–100). q matches display name or ID case-insensitively. | Existing PatientProfile array, assignment scoped for clinicians and unrestricted only for administrators. Existing requests without query parameters keep their shape and behavior. |
| POST /patients | Existing PatientProfileInput. | HTTP 201 and PatientProfile, administrator in authenticated mode. |
| GET /patients/{patient_id} | Path ID. | Existing patient and legacy predictions, assignment checked. |
| PATCH /patients/{patient_id} | Any nonempty subset of display_name, age, sex, notes. Only notes may be null to clear it. | HTTP 200 and updated PatientProfile, administrator only. Patient identity, role and assignment are not mutable fields. |
| POST /patients/{patient_id}/medical-history/entries | ManualEntryInput below. | HTTP 200 and ManualEntryOutput, assigned clinician only. Exact event-ID replay returns the existing record. |
| GET /patients/{patient_id}/medical-history/entries | Optional current_only=true to omit superseded versions. | HTTP 200 and chronological ManualEntryOutput array, assigned clinician or administrator. |
| GET /patients/{patient_id}/medical-history | Existing request and response. | Manual entries appear as event_type manual_entry with data.details and data.superseded_by. |
| GET /digital-twin/{patient_id}/summary | Existing route. | Adds current_manual_entries. Existing Twin timeline includes the recorded events. |

Example request and response use synthetic values:

```json
{
  "event_id": "00000000-0000-0000-0000-000000000060",
  "occurred_at": "2026-01-02T10:00:00Z",
  "title": "Synthetic lab entry",
  "details": {
    "kind": "lab",
    "name": "Synthetic analyte",
    "numeric_result": 4.2,
    "unit": "mmol/L"
  }
}
```

```json
{
  "event_id": "00000000-0000-0000-0000-000000000060",
  "patient_id": "synthetic-a",
  "occurred_at": "2026-01-02T10:00:00Z",
  "recorded_at": "2026-01-02T13:00:00Z",
  "title": "Synthetic lab entry",
  "author": "synthetic-clinician",
  "source": "clinician_manual",
  "verification_status": "clinician_recorded",
  "corrects_event_id": null,
  "superseded_by": null,
  "details": {
    "kind": "lab", "name": "Synthetic analyte", "code": null,
    "numeric_result": 4.2, "textual_result": null, "unit": "mmol/L",
    "reference_interval": null, "specimen": null, "collected_at": null, "reported_at": null,
    "reported_source": null, "interpretation": null
  }
}
```

The discriminator details.kind is history (description), diagnosis (name, optional code), allergy (substance,
optional reactions and severity), medication (name, optional dose, route, frequency, dates, status, prescriber
and reported_source), vital (code, value, unit, optional reference_interval), lab (fields above), or note (text).
See the [Pydantic source](../backend/app/manual_clinical_entry.py) for precise constraints. Timestamp fields
require an ISO 8601 time with an explicit offset. Numeric values are finite. Vital units and known repository lab
code/unit pairs are validated. Arbitrary lab labels and units are recorded as supplied and receive no conversion or
inferred diagnosis. Unknown result and collection metadata remain null. The API derives author and recorded time.

To correct, submit a fresh event_id and set corrects_event_id to the current same-patient entry for that record.
The predecessor remains in the timeline. A stale predecessor or reused identifier with differing content yields
409, an invalid predecessor or malformed body yields 422, missing/expired session yields 401, and a forbidden role
or assignment yields 403. A missing patient for an otherwise authorized operation yields 404. The workspace's existing
body cap applies before JSON parsing. Do not supply an author or verification_status.

Display clinician_recorded separately from patient_reported, unverified and published clinician_verified evidence.
Show the original and correction chain when users select history. A medication status reflects the clinician's
statement at the observation time. It creates no order, active therapy record, safety input or prescription. A
manual entry appears in the existing Twin timeline but does not enter the committed PDF publication ledger,
clinical trend engine or disease-model readiness. Phase 13 should map verified extraction evidence by source and
approval, preserving collection, report and verification provenance.

## Phase 12 private medical files

The attachment router is available in a dedicated synthetic integration app. The main API on port 8001 does not mount it. Keep the production document, worker and publication gates disabled. The existing PDF contract stays under `/v2/patients/{patient_id}/documents`.

All paths below are relative to `/v2/patients/{patient_id}/medical-files`. Use the existing workspace session cookie, an allowed origin, and an assigned clinician reviewer. The patient comes from the URL and the uploader from the session.

| Method | Path | Request | Success |
| --- | --- | --- | --- |
| POST | base | Multipart `category`, `file` | `UploadItem` |
| POST | `/batch` | Multipart `category`, repeated `files` | `UploadItem[]`, in request order |
| GET | base | Optional `limit` from 1 to 100, default 50 | `MedicalFile[]`, newest first with file ID tie-break |
| GET | `/{file_id}` | UUID | `MedicalFile` |
| GET | `/{file_id}/status` | UUID | `MedicalFile` |
| GET | `/{file_id}/original` | UUID | Verified binary, attachment disposition, no-store |
| POST | `/{file_id}/flags` | JSON `{"code":"patient_identity_concern"}` or `{"code":"study_identity_concern"}` | Updated `MedicalFile` |

For a synthetic PNG from a browser camera in an isolated test app:

```js
const form = new FormData()
form.append("category", "lab_report")
form.append("file", cameraFile, "camera.png")
await fetch(`/v2/patients/${encodeURIComponent(patientId)}/medical-files`, {
  method: "POST", credentials: "include", body: form,
})
```

Let the browser generate the multipart boundary. For camera input, use `accept="image/jpeg,image/png"` and optionally `capture="environment"`. Use the actual MIME type and matching extension, and offer a file chooser for devices that ignore the capture hint. HEIC requires conversion before submission. For a batch, submit multiple `files` entries and one shared category. Keep uploaded files linked by the patient-scoped `file_id`, and never build a storage URL. Request an original through the authorized download route. Avoid inline previews of raw originals, and avoid shared caches or persistent browser storage.

Default limits are four files, 6 MiB per file, and 12 MiB plus 64 KiB for the entire multipart request. A test adapter can lower these limits. Supported MIME types are `image/jpeg`, `image/png`, and `application/dicom`. DICOM accepts `.dcm`, `.dicom`, or no extension for supported Part 10 content. JPEG accepts `.jpg` and `.jpeg`. Raw binary and ZIP uploads are unsupported. For PDF, use the existing single-file multipart contract with `file`, `kind`, and a UUID `Idempotency-Key` header. Mixed PDF and attachment batches are unsupported.

Attachment categories are `lab_report`, `prescription`, `radiology_report`, `chest_xray`, `echocardiography`, `ecg_report`, `kidney_ultrasound`, `kidney_ct`, `liver_ultrasound`, `liver_ct`, `cardiac_ct_mri`, `other_document`, and `other_imaging`. The category is an uploader label. Unknown technical fields are null.

```json
{
  "file": {
    "file_id": "9aed4490-9df0-4793-ae48-7ce8b58c4249",
    "patient_id": "synthetic-a",
    "display_name": "camera.png",
    "mime": "image/png",
    "category": "lab_report",
    "digest": "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef",
    "byte_count": 78,
    "uploaded_at": "2026-12-04T10:00:00Z",
    "expires_at": "2026-12-06T10:00:00Z",
    "uploader_id": "synthetic-doctor",
    "study_uid": null, "series_uid": null, "sop_uid": null,
    "modality": null, "body_part": null, "study_date": null, "study_time": null,
    "height": 8, "width": 9, "frames": 1, "pixel_data_present": null,
    "patient_identity": null,
    "processing_state": "metadata_extracted",
    "review_state": "awaiting_review",
    "conflict_code": null
  },
  "duplicate": false
}
```

`metadata_extracted` means bytes were validated within the supported profile and technical fields were registered. `awaiting_review` means a clinician has yet to resolve metadata concerns. Neither state conveys OCR results, scan matching, inference or publication. Show `metadata_conflict` as a review hold and disable download. The API returns a conflict for DICOM Patient ID mismatches, inconsistent study/series scope, and a reused SOP UID with different bytes. There is no automatic reassignment or flag clearing. Show `not_documented` patient identity as unknown, and `matching_tag` as a match to a tag in the submitted file. Treat these as unverified metadata.

Successful uploads return 201 if any file is new and 200 if all items are exact patient-and-category duplicates. Same bytes under a different category return 409. A batch with any rejected item saves none of the new files. Expired records return 410 for detail/status/download and are omitted from the list. The list is bounded and currently has no cursor.

Errors use `{"error":{"code":"...","request_id":"..."}}`. Expect 401 for missing/expired sessions, 403 for denied origin or role, 404 for out-of-scope patient or file, 409 for metadata conflicts and review holds, 410 after expiry, 413 for file/request/count or dimensions limits, 415 for type or profile mismatch, 422 for malformed input, and generic 503 for storage, integrity or database failure. Show error codes without logging file contents, raw metadata, or identifiers to analytics.

## Phase 13 extraction and review in the isolated integration app

The attachment uploader returns a `file_id`. An eligible report photo uses that same UUID as its `document_id` after an extraction request. PDFs already have a `document_id`. The routes accept the existing clinician session cookie and allowed origin. They require an active assignment to the patient in the path. Raw text and excerpts can contain patient information. Render them as text, keep them out of telemetry and browser persistence, and use the authenticated original-download route for source review.

Let `D = /v2/patients/{patient_id}/documents/{document_id}` and `F = /v2/patients/{patient_id}/medical-files/{file_id}`.

| Method | Path | Contract |
| --- | --- | --- |
| POST | `D/extraction` | No request body. Returns 202 with the existing document status schema. Repeated requests return current status without adding a run. |
| POST | `F/extraction` | Same contract for a registered JPEG/PNG report in `lab_report`, `prescription`, `radiology_report`, or `other_document`. |
| GET | `D` | Existing document status, including queued, extracting, review required, or failure with a sanitized code. |
| GET | `D/extraction/text` | Completed active run with `run_id`, `result`, `page_issues` and `extracted_pages` containing `number`, `text`, `method` and nullable `issue`. Returns 409 until available. This read is audited. |
| GET | `D/candidates` | Existing cursor-based candidate list. |
| GET | `D/candidates/{candidate_id}` | One candidate with proposal, uncertainty flags, evidence, source anchors and latest review. |
| POST | `D/reviews` | Existing UUID `Idempotency-Key` and JSON `candidate_id`, `expected_revision`, `decision`, optional `note`, and optional `corrected` finding. `correct_and_accept` requires a corrected finding and note. |
| POST | `D/reviews/{review_id}/publication` | Only registered in the isolated app when its existing transactional writer is injected. Optional `corrects_event_id` query parameter. Returns the committed receipt on success or replay. |

The status object uses `status` with values such as `queued`, `extracting`, `review_required`, `reviewed`, and `failed`. A candidate includes its own `revision`, `extraction_status`, `flags`, `proposed`, `evidence`, and `latest_review`. For lab observations, the existing proposal fields are `kind`, `code`, `name`, `value`, `unit`, and `effective`. Unknown codes and values can be null. Show the original or reported textual result from `evidence.original_value` or `evidence.text_result`. Display contextual fields only when present. `reference_interval` and `reported_flag` are transcribed text. `collection_time`, `observation_time`, and `report_time` use `{precision: "day" | "instant", value: string}` or null. Anchors include a page number, text, method, and inclusive start/exclusive end text offsets. Spatial boxes can be null. Review output includes `corrected` and `supersedes_review_id`; preserve the original candidate and anchors alongside the decision.

Handle 401 for missing or expired sessions, 403 for role/origin, and 404 for missing or out-of-scope items. Handle 409 for stale revisions, pending review, unresolved conflicts or text still processing, 415 for unsupported extraction sources, and 422 for ineligible publication or invalid input. Failure responses use the existing `error.code` and `error.request_id` envelope. OCR dependency errors surface in the job status. DICOM and scan-only image categories retain their technical ingestion metadata.

Keep extraction, clinician review, publication, and diagnostic interpretation distinct in the UI. Review-only candidates can retain evidence without becoming chart observations. If the target writer is absent, hide publication controls.

## Phases 14–18 isolated clinician integration

These routes are mounted explicitly in the synthetic integration app. Requests use the workspace session cookie and allowed origin, and require an assigned clinician. Path identifiers come from existing patient, document and study records. Use `Cache-Control: no-store` and keep source excerpts and study identifiers out of shared storage and analytics.

| Method | Path | Request and result |
| --- | --- | --- |
| GET | `/v2/patients/{patient_id}/documents/{document_id}/scan-associations` | Optional `after` revision, default zero. Returns `status`, `source_candidate_ids`, `proposals`, `history` and nullable `next_after`. Proposals include `study_uid`, `series_uids`, comparison status and per-field evidence. |
| POST | Same path plus `/reviews` | UUID `Idempotency-Key` and JSON review. Returns 201 with persisted revision, actor, decision and evidence. |
| GET | `/v2/patients/{patient_id}/longitudinal-evidence` | Patient identity, capture time, manual and committed laboratory histories, active event IDs, trends, imaging study metadata and association history. |
| GET | `/v2/patients/{patient_id}/clinician-report` | Longitudinal view plus reviewed radiology statements, reconciliation, medication safety, model readiness, missing/conflicting/unsupported evidence and limitations. |
| POST | `/v2/patients/{patient_id}/research/heart-benchmark` | Seven explicit fields. Returns benchmark positive-class score, threshold, artifact version, outcome and evidence status. The result is ephemeral and remains outside clinical evidence. |

Example association review:

```json
{
  "study_uid": "2.25.1",
  "expected_revision": 0,
  "decision": "confirm",
  "note": "Clinician checked the source report and study identifiers",
  "corrected_study_date": "2026-02-11"
}
```

`decision` also accepts `reject`. Omit the correction when unused. The response includes the original and assessed comparisons. Use 409 conflict to show a stale revision or unresolved identity/metadata problem. Other status codes follow the isolated document contract. Snapshot requests exceeding server limits return 413. A confirmed association concerns metadata. It does not verify the diagnostic interpretation.

Example research heart input:

```json
{"age":55,"sex":1,"cp":1,"trestbps":130,"chol":220,"fbs":0,"restecg":0}
```

Use the UCI release encodings and units. Additional legacy fields in this version are rejected. Never derive missing inputs from unrelated observations. The benchmark class concerns an angiographic label, and the score is unsuitable as a future risk estimate. Keep display of research output distinct from verified chart evidence.

## Phase 20 patient-owned access handoff

These are backend routes implemented for a future patient/doctor client; no frontend source was changed or mounted as
a production workflow. They require authenticated PostgreSQL mode, the existing HTTP-only secure session cookie,
browser credentials, and the configured allowed origin. The new routes are unavailable in local JSON development mode.

| Method and path | Request and response | Role/state |
| --- | --- | --- |
| `POST /auth/register/patient` | `{username,password,display_name}`; `201` returns username, role `patient`, and null verification status; sets the session cookie. | Public registration. |
| `POST /auth/register/doctor` | Same plus required `jurisdiction`; `201` returns role `doctor` and status `pending`; sets the cookie. | Public registration; must await administrator status. |
| `GET /v2/me/profile` | Returns `{patient_id,public_id,profile}`. | Patient account only. |
| `PATCH /v2/me/profile` | `{display_name}`; returns the updated profile envelope. | Patient account only; display name only, no demographic/clinical edits. |
| `GET /v2/doctors/me/status` | Returns status, display name, jurisdiction, submitted/decision timestamps. | Doctor account only. |
| `PUT /v2/admin/doctors/{doctor_username}/verification` | `{status: verified\|suspended\|rejected, verification_reference?: string|null}`; returns username and status. | Administrator only; this does not prove external credential verification. |
| `POST /v2/me/sharing-challenges` | Returns `{challenge,expires_in_seconds:300}`. | Patient account only; raw token is single-use, show/share promptly, and never persist it unnecessarily. |
| `POST /v2/doctors/access-requests` | Exactly one of `{patient_public_id}` or `{sharing_challenge}`, plus `scopes` (1–5 unique supported scopes); returns `201 {request_id,status:pending,scopes}`. | Verified doctor only; request is not a grant. |
| `GET /v2/me/access-requests` | Up to 100 request rows with id, scopes, status, time, doctor name and jurisdiction. | Patient account only. |
| `GET /v2/doctors/access-requests` | Up to 100 rows with request id, `patient_public_id`, scopes, status and timestamps. | Verified doctor only; internal patient ID is not disclosed before consent. |
| `POST /v2/me/access-requests/{request_id}/decision` | Approve with `{approved:true,scopes:[...]}` (subset of requested scopes), or deny with `{approved:false}`. Returns request id, status, grant id and scopes. | Owning patient only; approved grants expire after 90 days. |
| `GET /v2/me/grants`, `POST /v2/me/grants/{grant_id}/revoke` | List grant metadata; revoke returns `{grant_id,status:revoked}`. | Patient account only. Revocation applies to subsequent authorized requests. |
| `GET /v2/doctors/grants` | Lists approved grants with grant id, patient id/name, scopes and dates. | Verified doctor only. |
| `PUT /v2/me/notification-preferences` | `{access_notifications: every_access\|daily_summary\|off}`. | Patient account only. `off` suppresses new outbox records; it does not erase existing inbox entries. |
| `GET /v2/me/notifications?limit=50` | `{mode,items}`; limit 1–100. Daily summaries contain date/count; individual items contain access metadata. | Patient account only. In-app inbox only; no email, SMS, push, or delivery worker exists. |
| `POST /v2/me/notifications/{notification_id}/read` | Returns `{notification_id,read:true}`. | Owning patient only; idempotent. |
| `GET /v2/me/access-events?limit=100` | Latest event metadata; limit 1–200. | Patient account only; no document text or clinical payload is returned. |

Supported grant scopes are `records:read`, `documents:review`, `clinical_notes:write`, `clinical_records:amend`, and
`medications:manage`. Server route mapping is authoritative; medication context reads use `records:read`, saved
medication-check writes use `clinical_records:amend`, and adding medication-course events requires
`medications:manage`. Model-prediction routes are outside this grant contract. Patient-submitted history remains
unverified and does not become clinician-authored evidence. Handle `401`, `403`, `404`, `409`, and `422` without
revealing whether an inaccessible patient chart exists.

See [Phase 20 architecture](PHASE20_PATIENT_OWNED_ARCHITECTURE.md), [access/notification API detail](PHASE20_ACCESS_NOTIFICATIONS.md),
and [implementation report](PHASE20_IMPLEMENTATION_REPORT.md). Do not enable a patient/doctor production workflow
without separate review of credential verification, account recovery, monitoring, privacy requirements and UI design.

## Phase 19 handoff

No Phase 19 routes or frontend schemas were added or changed. The isolated seven-input heart benchmark remains available through its existing contract. Phase 19 tabular, ECG and CXR checkpoints stay offline and are not registered as callable models; no model-specific response schema is available. Existing missing-input, unavailable-model and research-only states still apply. Local synthetic OCR recognition and the live PostgreSQL correction/publication/no-medication integration test passed in the isolated non-root WSL environment. OCR candidates still require clinician review; use the existing correction and publication routes, and never show an OCR finding as verified until the workflow records that decision.

## Phase 21 research-model status

No Phase 21 endpoint, response schema, model registry entry, or frontend integration was added. The new diabetes, ECG, and pediatric CXR models are offline research artifacts stored outside Git; they are not callable from the API. Continue to show existing unavailable/blocked model states. The binary ECG task is not a general heart-disease prediction, UCI dataset 529 is a symptom-survey task, and the pediatric 28×28 CXR result does not establish adult performance. Do not map the new research artifacts onto legacy disease contracts or present their scores as clinical predictions. See the [Phase 21 model evaluation](PHASE21_SEVEN_MODEL_EVALUATION.md).

## Phase 22 research-model status

Phase 22 added no route, response schema, frontend contract, release-manifest entry or callable model. The new CKD, ILPD and UCI dataset 529 tabular checkpoints plus repeated ECG/CXR checkpoints are offline research artifacts outside Git. Existing unavailable/blocked model states remain authoritative. Do not surface the CKD near-perfect test result as a clinical claim; patient-level independence and prediction-time feature availability remain unverified. Keep UCI 529 symptom-survey classification distinct from prospective diabetes risk, PTB-XL ECG distinct from general heart disease, and pediatric 28×28 PneumoniaMNIST distinct from adult/general lung diagnosis. Kidney/liver imaging and sepsis/stroke cohort models remain unavailable. See the [Phase 22 seven-disease report](PHASE22_SEVEN_DISEASE_TRAINING.md), [leakage assessment](PHASE22_LEAKAGE_AND_VALIDATION.md) and [final report](PHASE22_FINAL_IMPLEMENTATION_REPORT.md).

## Phase 23 verified runtime status

The current loaded app's OpenAPI contains 77 paths / 83 operations. The custom `medtwin_session` cookie dependency is enforced but is not represented by an OpenAPI security scheme; clients still need credentials and the configured allowed origin. The secure document/medical-file API, isolated longitudinal-evidence and clinician-report routes, scan-association API, and heart research benchmark are not mounted when `MEDTWIN_DOCUMENT_API` is unset. Do not wire these from source-module definitions or test-only routers. Existing legacy `/predict/*` and image routes remain present and return unvalidated/demo warnings; they are not the Phase 22 checkpoints. No new endpoint or model is callable and no frontend source was changed. See [Phase 23 API contracts](PHASE23_API_CONTRACTS.md), [frontend handoff](PHASE23_FRONTEND_HANDOFF.md), and [final report](PHASE23_FINAL_REPORT.md).

## Phase 24 verified runtime status

The Phase 24 authenticated-mode OpenAPI audit still reports 77 paths / 83 operations. It now declares
`WorkspaceSessionCookie` as an API-key security scheme in the `medtwin_session` cookie for protected operations.
`/health`, `/auth/login`, `/auth/session`, and patient/doctor registration remain documented without that requirement;
`/auth/logout` is protected. The scheme describes authentication only, not role, patient assignment, ownership,
consent, or grant authorization. Browser requests must include credentials and use an allowed origin; the session
cookie remains HttpOnly, SameSite=Strict, and Secure by default.

The Phase 24 audit was run with `MEDTWIN_DOCUMENT_API` unset. Document and medical-file routes, evidence and
clinician-report routes, scan association, and the isolated heart benchmark remain unmounted. Their test-only or
service-builder schemas are not callable frontend contracts. The five Phase 22 artifacts now have a separate
metadata-only research catalogue, but no frontend endpoint or response schema was added. Do not invoke those
checkpoints through legacy prediction routes. See the [Phase 24 frontend handoff](PHASE24_FRONTEND_HANDOFF.md),
[OpenAPI audit](PHASE24_API_CONTRACT_AUDIT.md), and [final report](PHASE24_FINAL_IMPLEMENTATION_REPORT.md).

## Phase 25 offline registry

No HTTP routes or response schemas changed. The offline research catalogue now records evaluated versions `sepsis_research_v1` and `stroke_status_research_v1` with inference disabled. These are an hourly ICU label benchmark and a cross-sectional survey status benchmark. The future stroke-risk task is unavailable with `LONGITUDINAL_STROKE_DATA_ACCESS_BLOCKED`. Continue using the existing unavailable/synthetic clinical status. Do not display a patient inference or a future stroke-risk result from these catalogue entries.

## Phase 26 local profiles

See [the Phase 26 handoff](PHASE26_FRONTEND_API_HANDOFF.md) for the opt-in catalogue, bounded inference worker and assembled private document workflow. The default application remains gated; the profile does not create clinical diagnoses or auto-publish findings.

## Phase 27 browser integration

See the [Phase 27 frontend handoff](PHASE27_FRONTEND_INTEGRATION_HANDOFF.md) for verified browser contracts and pending UI work. The [connected run](PHASE27_BROWSER_END_TO_END_REPORT.md) separates existing workspace controls from credentialed browser calls to the local workflow.

## Phase 28 verified availability and imaging errors

The current authenticated default-app OpenAPI snapshot contains 77 paths / 83 operations and declares the existing
`WorkspaceSessionCookie` scheme. The snapshot is outside Git at
`D:\MedTwinAI-phase28\metrics\phase28_openapi_default.json`. No endpoint or response schema was added in Phase 28.
Document, medical-file, clinician-report, association, and research routes remain profile-gated; source-level route
builders are not evidence that those endpoints are enabled.

For a DICOM upload, the server validates category against parsed modality before storing the file. Display CT as CT,
not as a chest X-ray. A mismatch returns HTTP 422 with `error.code=modality_category_mismatch`; missing and
unsupported modalities also fail validation. Do not silently rewrite category or infer image findings from metadata.
The correction-aware association history and reviewed publication semantics are unchanged.

See the [Phase 28 frontend handoff](PHASE28_FRONTEND_HANDOFF.md), [API contract audit](PHASE28_API_CONTRACTS.md),
and [feature availability table](PHASE28_FEATURE_AVAILABILITY.md) before wiring any gated workflow.

## Phase 29 contract verification

Phase 29 added no default-app route or response schema. The authenticated default remains 77 paths / 83 operations
and is byte-identical to the Phase 28 snapshot. The local document/publication profile exposes 22 additional
operations; the research-metadata profile exposes three. These are opt-in source/runtime contracts and are not
available merely because their routes appear in the [Phase 29 API comparison](PHASE29_API_CONTRACTS.md).

For frontend planning, follow the existing request models and the live schema from the specifically approved runtime
profile. The connected profile requires authenticated session cookies, configured origin allowlisting and patient
assignment. Document OCR candidates remain unverified until clinician correction/review and explicit publication.
Research inference remains disabled (`503`, `research_disabled`) and must be displayed as unavailable; no new model
response contract or frontend integration was added. Synthetic request journey and expected authorization/error
behavior are in the [connected demo report](PHASE29_CONNECTED_DEMO.md). No frontend source was modified.

Before any later client implementation:

1. Confirm the deployment's live OpenAPI profile and do not infer availability from source routes or test snapshots.
2. Send session credentials only to an approved origin; handle `401`, `403`, `404`, `409`, and `422` without
   disclosing inaccessible patient details.
3. Keep OCR candidates visibly unverified through clinician review; publish only after an explicit accepted/corrected
   decision. Preserve source anchors and corrections in the UI.
4. Treat scan association as a clinician-reviewed metadata link, not an image interpretation or diagnosis.
5. Render research models as unavailable while inference is disabled; do not fabricate scores or map these artifacts
   onto legacy disease inputs.
6. Preserve medication-history status and correction provenance; manual medication evidence is not an active order.
