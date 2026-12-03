# Frontend and backend integration handoff

## Routes and contract status

| Capability | Existing route or proposed schema | Status |
| --- | --- | --- |
| Unified patient history | GET /patients/{patient_id}/medical-history, POST suffixes /patient-reports and /consultations. Existing MedicalHistoryEvent and submission schemas. | Existing workspace routes |
| Document lifecycle | POST /v2/patients/{patient_id}/documents, GET /{document_id}, GET /{document_id}/original, GET /{document_id}/candidates, POST /{document_id}/reviews relative to that document collection. | Disabled and absent from application OpenAPI |
| Verified observations | PageQuery and ObservationPage | Internal, unmounted |
| Longitudinal Twin input | LongitudinalEvidence | Internal, unmounted. Existing legacy Twin routes have separate contracts. |
| Descriptive trends | TrendEvidence | Internal, unmounted |
| Medication reconciliation | EvidenceRequest and ReconciliationContract | Internal, unmounted |
| Medication safety | SafetyContract | Internal, unmounted |
| Disease model readiness | ModelFeatureReadiness | Internal, unmounted |
| Clinical evidence | EvidenceRequest and EvidenceSummaryContract | Internal, unmounted |
| Treatment comparison | ComparisonBody and ComparisonContract | Internal, unmounted |

[Existing routes](../backend/app/main.py), [document schemas](../backend/app/document_routes.py), and
[proposed Pydantic schemas and response adapters](../backend/app/clinical_api_contracts.py) define exact fields and
nullability. Existing schemas are available through the application's OpenAPI in an authorized local environment.
For offline schema export from the repository root set PYTHONPATH to the backend directory and repository root and
serialize app.clinical_api_contracts.offline_schemas() to JSON. The proposed schemas are intentionally absent from
the running application's OpenAPI.

## Authentication, errors, and ordering

- Existing authenticated workspace calls use the HttpOnly session cookie and existing role, assignment, consent
  and origin checks. Existing history has no cursor. It returns its established chronology and uses an event ID
  for mutation replay. Preserve existing error envelopes for legacy routes.
- The document contract uses an authenticated assigned clinician session, UUID document and candidate IDs, a
  UUID Idempotency-Key for upload and review, and expected_revision for review. Upload is multipart PDF with a part
  limit and envelope cap. Review JSON is capped at 32,768 bytes. Binary operations additionally require approved
  private storage and retention. Production launch rejects MEDTWIN_DOCUMENT_API activation.
- Document route errors use an error object with code and request_id. Session absent, expired or invalid is 401.
  Role forbidden is 403. Missing or out-of-scope identities are 404. Expiry is 410. Revision or idempotency
  conflict is 409. Oversized requests are 413, media mismatch 415, malformed payload 422, and a dependent
  service failure is 503. An outer request limiter can return a generic detail envelope for a body rejected
  before the router. Do not display raw exception text or echo failed input values.
- Existing candidate and verified observation page contracts cap limits at 100. Cursors are opaque, scoped and
  time-limited. Follow next_cursor until null. The internal observation read orders by clinical date and event ID
  under its publication watermark. Snapshot summaries preserve stable, source-specific ordering. Comparison
  options retain clinician display order. Future HTTP patient and actor identity must come from path and session.
  Read-only contracts need no mutation idempotency key.

## Synthetic examples

An empty committed page is `{"items":[],"next_cursor":null}`. A proposed comparison request is shown below.
The payload is a contract fixture and has no mounted HTTP destination.

```json
{
  "options": [
    {"option_id":"option-a","display_name":"Synthetic option A","kind":"other"},
    {"option_id":"option-b","display_name":"Synthetic option B","kind":"medication",
     "medication":{"name":"metformin"}}
  ],
  "candidate_refs":[]
}
```

Candidate review is separate from verified publication. Clinical evidence projections include receipt and anchor IDs
without raw document bytes, storage references, review-note text or model scores. Medication references are
minimized to provenance, identity, evidence status and course linkage. Some source metadata is deliberately absent
from the transport projection. Future HTTP response limits and access audit behavior require review before mounting.
All clinical prediction blockers and unavailable proposed-option safety checks remain visible.
