# Phase 29 connected synthetic workflow

## Result and environment

The authenticated synthetic journey passed against the actual configured FastAPI app and a disposable PostgreSQL
16.16 database (`medtwin_phase29`, schema `phase29_clean`) on loopback. It was an in-process `TestClient` run, not a
network/uvicorn test. It used isolated runtime logins for workspace, worker, projection, and publisher roles; private
configuration and document storage remained outside the repository. No real patient information was used.

The repeatable, fail-closed runner is [phase29_connected_demo.py](../scripts/phase29_connected_demo.py). It requires
an explicit `--confirm-disposable` acknowledgement and validates the exact database, schema, server version, loopback
host, distinct role identities, and private storage/config locations before writing.

## Verified journey

| Stage | Observed result |
| --- | --- |
| Authentication and patient setup | Anonymous access denied; secure cookie attributes checked; two synthetic patients created; clinician assignment applied. |
| Origin and authorization | Disallowed-Origin write denied; assigned clinician permitted; cross-patient and unassigned access denied. |
| Medication history | Manual clinician entry and correction preserved; no active medication course was created. |
| Lab document | Synthetic PDF quarantined; local OCR produced review-required findings; clinician corrected the result; publication was explicit and idempotent; original OCR proposal remained preserved. |
| Imaging ingestion | Synthetic DX and CT DICOM files accepted under their respective categories. CT-as-X-ray, missing modality, unsupported modality, malformed DICOM, and unknown category were rejected without persistence. |
| Scan/report association | Synthetic radiology PDF OCR candidates remained unverified until individually reviewed; exact study metadata association was clinician-confirmed and idempotently replayed. |
| Longitudinal evidence and report | Corrected lab history, medication provenance, metadata association, and reviewed radiology statement were present; cross-patient clinician report access returned 404. |
| Research and audit | Research catalogue was metadata-only; inference returned `503 research_disabled`; no prediction row was written; projection role could not mutate audit history. |

The scan association verified metadata linkage only; it did not establish or generate an imaging diagnosis. OCR output was
not published until clinician correction and explicit publication. No medication was automatically prescribed or
activated.

## Synthetic request examples

The connected run used synthetic values only. Replace IDs with values returned by the authenticated API; the JSON is
an example of the manual history request shape exercised by the runner:

```http
POST /patients/{patient_id}/medical-history/entries
Content-Type: application/json
```

```json
{
  "event_id": "00000000-0000-0000-0000-000000000291",
  "occurred_at": "2026-01-03T10:00:00Z",
  "title": "Synthetic medication history",
  "details": {
    "kind": "medication",
    "name": "Synthetic medication A",
    "dose": "500 mg",
    "route": "oral",
    "frequency": "daily",
    "status": "historical"
  }
}
```

A correction uses a new event ID and points to the prior event through `corrects_event_id`; it does not activate a
medication course:

```json
{
  "event_id": "00000000-0000-0000-0000-000000000292",
  "occurred_at": "2026-01-03T10:00:00Z",
  "title": "Synthetic medication correction",
  "details": {
    "kind": "medication",
    "name": "Synthetic medication A",
    "dose": "250 mg",
    "route": "oral",
    "frequency": "daily",
    "status": "historical"
  },
  "corrects_event_id": "00000000-0000-0000-0000-000000000291"
}
```

The OCR workflow uses multipart upload (`kind=lab_report`, synthetic PDF), then extraction, candidate review with
`decision=correct_and_accept`, and an explicit publication request. Candidate IDs, revision, anchors, and the
correction object must come from the API response rather than being fabricated by the client. A metadata association
request is separately clinician-reviewed and remains metadata-only.

The disabled inference response was verified with:

```http
POST /research/inference/sepsis_research_v1
```

The response was HTTP `503` with `error.code=research_disabled`; the client must show the model as unavailable and
must not display a score or substitute a legacy/synthetic estimate.

## PostgreSQL grant repeatability

A second disposable migrated database (`medtwin_phase29_existing`, schema `phase29_clean`) received all 12
migrations. The explicit grants command was run three times. All four runtime roles passed their permission checks,
and effective table, column, and routine permission snapshots did not change across reapplication.

## Limits

This is integration evidence for a synthetic local profile, not production deployment, external-network behavior,
clinical validation, penetration testing, or authorization to mount the gated routers in another environment. The
test runner only writes synthetic records to its explicitly confirmed disposable target.
