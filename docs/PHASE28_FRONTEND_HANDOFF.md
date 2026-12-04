# Phase 28 frontend handoff

No frontend source was modified and Phase 28 added no public or default-app endpoint. The current authenticated
default-app schema was generated at `D:\MedTwinAI-phase28\metrics\phase28_openapi_default.json` and contains
77 paths / 83 operations with the existing `WorkspaceSessionCookie` security scheme.

Feature-gated document, medical-file, evidence, clinician-report, association, and research routes must not be
assumed available from source definitions alone. The local research catalogue requires authenticated workspace
and explicit loopback configuration. Research inference further requires explicit local artifact trust and remains
research-only. The assembled document workflow has separate rootless POSIX, PostgreSQL, role, storage, and
synthetic-scope prerequisites. No clinical production model endpoint was enabled.

For modality validation, surface a 422 `modality_category_mismatch` response as a correctable upload error; do not
silently relabel CT as chest X-ray. Missing or unsupported DICOM modalities also fail validation. A valid upload
response is metadata registration, not interpretation, diagnosis, or clinician publication.

Preserve existing cookie credentials, origin restrictions, patient authorization, correction history, and explicit
publication behavior. The [Phase 27 handoff](PHASE27_FRONTEND_INTEGRATION_HANDOFF.md) remains the workflow-level
reference.
