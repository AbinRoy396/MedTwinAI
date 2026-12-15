# Security review for synthetic workspaces

Authentication uses salted scrypt, server-side session digests, expiry checks, logout and HttpOnly SameSite Strict cookies. Keep secure cookies enabled. Use explicit allowed origins. Review the origin check on writes when changing proxy or domain settings. Never enable local authentication bypass on shared services.

The medication reference endpoint requires a verified doctor or clinician reviewer. Safety reads require ownership, assignment or a live scoped grant. Doctor grants are checked again within the transaction and against the request grant identity. Writes require appropriate scopes. Review revisions prevent stale overwrite. A new evidence snapshot needs fresh decisions. Patient responses exclude review notes and unreleased findings.

Tests cover expiry, revocation while a request is paused, cross-patient denial, wrong roles, clinician decisions, rollback, history and patient release. See test_v11_grants.py, test_phase20_patient_access.py, test_workspace.py and test_safety_workflow.py under backend/tests. Values in safety SQL are bound. Dynamic evidence table names come from a fixed list. The dashboard renders text through React and limits finding links to DailyMed and KDIGO. This review does not constitute a penetration test.

The previous disposable database rejected its old credential. The ignored standalone password file was removed after checking tracked status and scanning selected temporary artifacts. The release database was local and disposable. Keep DATABASE_URL in private environment configuration. The frontend public URL must contain no secret. Use randomized test accounts. Avoid exporting browser storage, request bodies or database backups as CI artifacts.

Residual risks include incomplete evidence, local demo configuration, unverified production proxy behavior and reliance on accurate manual grants. Recheck dependency advisories and rotate deployment secrets before any shared deployment.
