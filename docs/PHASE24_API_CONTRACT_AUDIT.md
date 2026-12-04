# Phase 24 API contract audit

## Generated active contract

The audit used the loaded `app.main:app`, authenticated mode, and an unset `MEDTWIN_DOCUMENT_API` flag. The
generated inventory contains **77 paths / 83 operations**. The full snapshot is stored outside Git at
`D:\MedTwinAI-phase24\metrics\phase24_openapi.json`.

The snapshot records per-operation cookie security. Protected routes reference `WorkspaceSessionCookie`; the
health, login, session, and registration exceptions do not. This does not describe role or patient-level
authorization.

## Not represented

Secure document/medical-file routes, evidence and clinician report, scan association, and the isolated heart
benchmark are absent from this schema. They require service-backed construction and remain unmounted. Do not build
frontend requests to them based on source-only/test-only contracts.

Audit source: [phase23_api_contract_audit.py](../scripts/phase23_api_contract_audit.py), reused without changing
its route inventory behavior. Snapshot generation emitted existing Pydantic protected-namespace warnings.
