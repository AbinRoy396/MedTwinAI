# Phase 28 patient API regression

No patient API schema or authorization policy changed in Phase 28. The authenticated workspace suite was rerun
against the migrated, disposable PostgreSQL 16.16 database using synthetic accounts and patients:

- `backend/tests/test_phase11_workspace.py`: 4 passed, 0 failed, 180 warnings in 12.88 seconds.
- The test profile used authenticated PostgreSQL storage, HTTPS test-client URLs, and synthetic records only.
- The full backend regression also passed: 456 passed, 0 failed, 23 skipped.

The suite covers role/session enforcement, assignment visibility, clinician-authorized entries, patient-scoped
access, corrections, and audit behavior. No production database or real patient record was accessed.

For the established routes and behavior, see the [Phase 27 patient workflow](PHASE27_PATIENT_WORKFLOW.md) and
[frontend API handoff](FRONTEND_API_HANDOFF.md).
