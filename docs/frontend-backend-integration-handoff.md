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

## Phase 9C adapter and example payloads

The proposed contracts are still unmounted. [ClinicalApiAdapter](../backend/app/clinical_api_adapter.py) takes the
session token and path patient ID as separate arguments. Its observation input is limit and opaque cursor. Its
evidence input is `{"candidate_refs":[]}`. The comparison input shown above is passed as bounded JSON bytes.
Its output is the exact Phase 7A contract. The evidence response's top-level fields are patient_id,
source_snapshot_id, generated_at, longitudinal, trends, medications, medication_safety, model_readiness,
missing_information, conflicting_evidence, unsupported_evidence and limitations.

Synthetic examples using existing interfaces:

| Established interface | Synthetic input and response detail |
| --- | --- |
| POST /auth/login | `{"username":"phase8-clinician","password":"synthetic-demo-only"}` illustrates the shape. Successful output contains username and role and sets the session cookie. |
| GET /patients | Select a returned patient_id using the clinician's authenticated session. Identity belongs to the route or session, never a comparison option. |
| GET /patients/{patient_id}/medical-history | Returns a list of MedicalHistoryEvent records. Stable event_id, verification_status and correction references are meaningful independently of the legacy Twin. |
| POST disabled document review definition | Header Idempotency-Key is a UUID. Example JSON `{"candidate_id":"00000000-0000-0000-0000-000000000001","expected_revision":1,"decision":"accept"}`. ReviewOutput returns the authenticated reviewer and latest review event fields. |
| GET /digital-twin/{patient_id} | Existing legacy Twin response. Do not substitute its descriptive or demo model fields for a future committed clinical evidence view. |
| Unmounted evidence adapter | LongitudinalEvidence holds observations and eligible/latest IDs. ReconciliationContract returns snapshot_id, as_of, records and discrepancies. SafetyContract carries catalog_version, checks, missing_context and limitation. |
| Unmounted comparison adapter | ComparisonContract includes comparison_id, captured_at, ordered options and model_readiness. Proposed-medication safety is explicitly unsupported. |

Frontend source connects legacy authentication, patient selection, Twin and medication views. It has no integration
for the new document/evidence/comparison workflow. The API mount and browser rehearsal remain blocked pending approval.
