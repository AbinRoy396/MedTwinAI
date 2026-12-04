# Phase 24 API mounting decisions

## Mounted in the ordinary application

The loaded `app.main:app` includes the workspace router and patient-owned access router, the existing legacy
workspace, Digital Twin and medication-context routes, and legacy prediction/image routes. This is an observed
OpenAPI fact, not an endorsement of clinical model readiness.

## Intentionally not mounted

The secure document/medical-file API is mounted only by `mount_document_api` when `MEDTWIN_DOCUMENT_API=1` and its
required persistent services are configured. Longitudinal evidence/clinician report, scan/report association and
the heart benchmark are constructed from explicit service dependencies and are currently included only in isolated
test applications.

We did not unconditionally mount these routers: they require configured PostgreSQL-backed service dependencies,
specific authorization/audit wiring, and deployment gates. Existing deployment readiness checks reject enabling
clinical publication, automatic Twin mutations and other protected capabilities without their required setup.
No feature flag was enabled in this phase.

The exact generated route surface is in the external snapshot
`D:\MedTwinAI-phase24\metrics\phase24_openapi.json` and summarized in
[the API contract audit](PHASE24_API_CONTRACT_AUDIT.md).
