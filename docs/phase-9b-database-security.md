# Phase 9B database security and transaction verification

[Migration 008](../backend/migrations/008_clinical_lock_capabilities.sql) installs three narrow
security-definer functions for exact session-digest, assignment and document locks. They use a fixed pg_catalog
search path and explicitly qualify source relations. Default public execution is revoked. Session expiry is checked
against the database clock. Document reads retain the same transaction lock boundary. Restricted projection logins
do not need direct update rights on users, sessions, assignments or documents.

## Roles and permissions

| Role | Allowed operations | Boundary |
| --- | --- | --- |
| Workspace application | Existing sign-in, workspace chart and assignment operations, document upload and review, replay and audit append | No schema DDL, clinical ledger writes or audit mutation. Workspace authentication still requires access to password hashes. |
| Document worker | Read and claim documents, append and finalize runs, create candidates and append audit | No credentials, clinician review, publication or chart writes. Purge privileges are excluded and need a separate approved retention operation. |
| Clinical publisher | Read scoped sources, chart inputs and receipts, append event, provenance, receipt and audit | No chart or review changes, overwrite or delete privileges. |
| Clinical projection | Read scoped sources and ledger, use narrow lock functions | No clinical DML, credential reads or audit mutation. |
| Migration operator | Dedicated schema ownership, ledger and function ownership, DDL and reviewed grants | Separate from every runtime login. No runtime ownership or superuser access. |

The operator entry point is `python -m app.clinical_grants --expected-database ISOLATED_DB --schema DEDICATED_SCHEMA
--confirm-isolated --workspace WORKSPACE_ROLE --worker WORKER_ROLE --publisher PUBLISHER_ROLE --projection PROJECTION_ROLE`.
Set `DATABASE_URL` (or `DATABASE_URL_FILE`) to an owner connection for the explicitly isolated, disposable loopback
database. The required expected database and schema must match `current_database()` and `current_schema()` before
any grant is applied; `--confirm-isolated` is mandatory. Never point this command at a production database.

For a clean installation, first provision the dedicated schema and distinct non-privileged runtime roles, apply the
reviewed project migrations as the schema owner, then run the command above. For an existing isolated installation
that needs the Phase 27 ownership lookup grant, use the same command with that database/schema and role set; no
migration or table rebuild is required. Reapplication is idempotent and only grants the explicit privileges in
`app.clinical_grants.GRANTS`. It does not create passwords, change owners, revoke inherited/unexpected grants, or
repair broad role membership. Run the deployment-readiness role checks afterward; if they fail, stop and have the
database owner review excess privileges rather than widening or silently revoking access.

The tool validates the exact target, schema ownership, object presence, distinct non-privileged roles, and the absence
of schema `CREATE` privilege for runtime roles. It then applies explicit table, column and function grants. PostgreSQL
identity columns supplied defaults without runtime sequence `USAGE` in the restricted publication test. Explicit
`nextval` was denied. Never grant schema-wide default access to the roles.

## Verified locally

The focused Phase 9B run passed 46 tests, 0 failed, 0 skipped, 2 warnings on disposable PostgreSQL 16.13. The
separate role test executed workspace upload, worker claim, atomic publisher replay and projection reads under SET LOCAL
ROLE in a rollback-only schema transaction. It verified denial of direct clinical writes, audit append by projection,
password hash reads, sequence access and cross-patient projection. The committed publication suite separately exercised
authorization, exact replay, correction conflicts and rollback at each insert boundary.

The clinical foundation probe now checks schema identity, clinical migration versions, key uniqueness and effective
required or forbidden grants in addition to role identity, PostgreSQL 16 and verified TLS settings. Local role probes
passed. A real four-login TLS environment was unavailable. The operator probe retains the target-security approval
blocker. These roles trust the application to enforce patient assignment. Direct database access is restricted to the
service identities, and there is no RLS claim. The production gates remain disabled.
