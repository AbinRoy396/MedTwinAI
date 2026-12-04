# Phase 29 API contract comparison

## Evidence

OpenAPI snapshots were generated from the configured FastAPI application under three feature profiles and stored
outside Git:

| Profile | Snapshot | SHA-256 | Paths | Operations |
| --- | --- | --- | ---: | ---: |
| Authenticated default | `D:\MedTwinAI-phase29\metrics\phase29_openapi_authenticated_default.json` | `601F34F185A23EB7301D9112D338AC3615F04FC0033EF58076E2716B7711F9B5` | 77 | 83 |
| Local document + publication | `D:\MedTwinAI-phase29\metrics\phase29_openapi_local_document_publication.json` | `206A74A1A095689D27395A8D2834E710A9A12515C2AC4229B8A79E3AAA39BC9E` | 98 | 105 |
| Research metadata | `D:\MedTwinAI-phase29\metrics\phase29_openapi_research_metadata.json` | `EBFDAA4CC05B0C98C480D25E15D6AE255F2F6803873CB22C9C8CC34297F3A91C` | 80 | 86 |

The authenticated default snapshot is byte-for-byte identical to the Phase 28 snapshot. Comparing each opt-in
profile against that default found no removed operations. Each profile retained 99 common component schemas with
zero changed common schema definitions.

## Opt-in operations

The local document/publication profile adds these 22 operations; none is part of the authenticated default:

- `GET /v2/patients/{patient_id}/clinician-report`
- `POST /v2/patients/{patient_id}/documents`
- `GET /v2/patients/{patient_id}/documents/{document_id}`
- `GET /v2/patients/{patient_id}/documents/{document_id}/candidates`
- `GET /v2/patients/{patient_id}/documents/{document_id}/candidates/{candidate_id}`
- `POST /v2/patients/{patient_id}/documents/{document_id}/extraction`
- `POST /v2/patients/{patient_id}/documents/{document_id}/extraction/run`
- `GET /v2/patients/{patient_id}/documents/{document_id}/extraction/text`
- `GET /v2/patients/{patient_id}/documents/{document_id}/original`
- `POST /v2/patients/{patient_id}/documents/{document_id}/reviews`
- `POST /v2/patients/{patient_id}/documents/{document_id}/reviews/{review_id}/publication`
- `GET /v2/patients/{patient_id}/documents/{document_id}/scan-associations`
- `POST /v2/patients/{patient_id}/documents/{document_id}/scan-associations/reviews`
- `GET /v2/patients/{patient_id}/longitudinal-evidence`
- `GET /v2/patients/{patient_id}/medical-files`
- `POST /v2/patients/{patient_id}/medical-files`
- `POST /v2/patients/{patient_id}/medical-files/batch`
- `GET /v2/patients/{patient_id}/medical-files/{file_id}`
- `POST /v2/patients/{patient_id}/medical-files/{file_id}/extraction`
- `POST /v2/patients/{patient_id}/medical-files/{file_id}/flags`
- `GET /v2/patients/{patient_id}/medical-files/{file_id}/original`
- `GET /v2/patients/{patient_id}/medical-files/{file_id}/status`

The research-metadata profile adds `GET /research/models`, `GET /research/models/{model_id}`, and
`POST /research/inference/{model_id}`. Inference route presence is not availability: the connected run confirmed
inference remains disabled and returns `503` with `error.code=research_disabled`.

## Integration boundary

The connected synthetic workflow exercised these request/response contracts against the configured app and disposable
PostgreSQL 16 target. It checked the secure session cookie, patient assignment, clinician correction and publication,
DICOM category/modality enforcement, metadata-only scan association, longitudinal evidence provenance, clinician
report scoping, and disabled research inference. See the [connected demo report](PHASE29_CONNECTED_DEMO.md).

Use the [Phase 29 final report](PHASE29_FINAL_REPORT.md) and existing
[frontend API handoff](FRONTEND_API_HANDOFF.md) when planning client work. These are source/runtime contracts for the
named local profile, not authorization to enable a deployment profile. The snapshots are external test artifacts;
they are not committed API specifications or a promise that an arbitrary runtime has the same feature flags.
