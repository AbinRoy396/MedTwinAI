# Phase 1 unified medical history

This backend contract supports the synthetic academic workspace. It uses the existing patient timeline storage and PostgreSQL authorization. No frontend, database schema, or migration changes are required.

## Existing backend audit

The workspace already has patient profiles, structured EHR import and duplicate encounter detection, diagnoses, observations, medication and allergy histories, clinician review, saved safety checks, and purpose-specific consent. The existing activity endpoint serves the dashboard, while the Digital Twin export serves a larger snapshot. Neither provides a single provenance-aware chronological contract. The existing tests and evaluation reports cover synthetic conformance. They do not establish clinical validity. [Architecture](architecture.md) · [Research evaluation](evaluation_reports/research_evaluation.md) · [Medication evidence](medication-safety-evidence.md)

The chart-based and hypothetical assessments already use separate inputs. Recorded findings remain visible even with conflicting request values, including conflicting eGFR and medication lists. Existing checks flag missing and stale data. Confirmed medication date gaps included treating a populated future stop as already inactive, treating a future start as active, and using request time for a dated medication change. The shared interval logic now uses the effective date, with inclusive start and exclusive stop. A dated stop can close an earlier eligible course without closing a course scheduled to start later. Import no longer fills in undocumented dose, route, or frequency.

## Processing and interpretation

`normalized_history` projects observations, conditions, consultations, patient reports, medications, allergies, document links, historical predictions, and saved medication assessments from the current timeline. It sorts dated events by clinical timestamp, recorded timestamp, and identifier. Undated entries appear after dated entries. Same-time chart observations retain their raw units and values, with flags for conflicting values, different units, or absent units. The service performs no new clinical unit conversion.

The read model and the Digital Twin share observation ordering and medication reconciliation. A submitted patient report appears in history and the existing Digital Twin event stream, but does not enter chart-based medication calculations. A clinician-recorded consultation supplies dated diagnoses in history. Consultation diagnoses do not rewrite the chart problem list. New chart measurements and separate medication events use the existing state update routes. Historical prediction categories and saved safety checks remain intact.

New consultation and patient-report entries preserve the originating event and correction references. `clinician_recorded` indicates workspace account provenance. It does not attest to clinical correctness, external source verification, or licensure. `patient_reported` indicates information supplied as a patient report, with the submitting workspace account recorded separately. Legacy event verification is unknown and is returned as `unverified`. An opaque document UUID identifies a reference only. This phase does not upload, fetch, or verify documents.

## API contract for frontend integration

| Method and path | Request | Access |
| --- | --- | --- |
| `GET /patients/{patient_id}/medical-history` | None | Administrator or assigned clinician reviewer |
| `GET /patients/{patient_id}/medication-history` | None | Administrator or assigned clinician reviewer |
| `POST /patients/{patient_id}/medical-history/consultations` | Common fields plus optional `diagnoses` array and `notes` | Assigned clinician reviewer |
| `POST /patients/{patient_id}/medical-history/patient-reports` | Common fields plus `observation_name`, optional finite `value`, and optional `unit` | Administrator or assigned clinician reviewer recording a report |
| `POST /digital-twin/{patient_id}/medications` | Existing medication start, change, or stop payload | Administrator or assigned clinician reviewer. The reviewer’s workspace identity supplies the recorded prescriber label |
| `GET /digital-twin/{patient_id}/medications/context` | None | Administrator or assigned clinician reviewer |

The common POST fields are a caller-generated UUID `event_id`, a timezone-aware ISO 8601 `occurred_at`, and a `title`. Optional UUIDs `document_reference` and `corrects_event_id` refer to an opaque document or an earlier event of the same type for the same patient. Do not submit an author or verification status. The server derives provenance and `recorded_at`. Successful POSTs return HTTP 200 and one event. The history GETs return a chronological array of the same event shape:

```typescript
type MedicalHistoryEvent = {
  patient_id: string;
  event_id: string;
  event_type: string;
  occurred_at: string | null;
  recorded_at: string | null;
  source: string;
  author: string | null;
  verification_status: "unverified" | "clinician_recorded" | "patient_reported";
  document_reference: string | null;
  corrects_event_id: string | null;
  quality_flags: string[];
  data: Record<string, unknown>;
};
```

Keep the same UUID and body when retrying a submission. Identical submissions by the same actor return the original event. A reused UUID with different content or authorship returns 409. HTTP 422 covers invalid fields, future or timezone-less dates, and invalid correction references. The normal API returns 401 without a session, 403 for insufficient permission, and 404 for an authorized request to a missing patient. Existing researchers retain their separately consented pseudonymous measurement route. Research consent does not authorize either full-history route. Local unauthenticated synthetic demo mode can exercise these endpoints but cannot attest to clinician authorship. No patient self-service identity exists in the current workspace.

## Database teammate handoff

The implementation stores structured submissions in existing timeline events, so no new database capability is required for this phase. For the next schema discussion, consider immutable actor and event identifiers, append-only revision linkage scoped to the patient, structured document references with access controls, and indexes for patient-scoped chronological pagination. Legacy projections use derived IDs for records that lack source identifiers. Persisted observation and medication course IDs would allow reliable identity across edits, external synchronization, and multiple concurrent prescriptions of the same drug.

## Remaining limitations and next phase

Medication matching for start and stop reconciliation uses the documented drug name because there is no stable course identifier. Existing snapshots can retain separate medication entries and clinical log entries describing the same action. Generic legacy records lack explicit provenance and correction chains. The history GET currently returns the entire patient timeline. Patient uploads, OCR, patient-authenticated submission, and clinically adjudicated reconciliation remain outside this phase.

Next, agree on identifiers, revision semantics, and pagination with the database teammate. Validate the frontend integration with disposable synthetic fixtures before designing an upload and adjudication workflow.
