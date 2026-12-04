# Phase 28 PostgreSQL grants

## Operator guard

The grants command now requires explicit `--expected-database`, `--schema`, and `--confirm-isolated` arguments in
addition to all four pre-created runtime role names. Before granting, it checks the exact database and schema,
requires a loopback server address, validates schema ownership, checks the required objects, rejects privileged or
duplicate runtime roles, and refuses runtime `CREATE` privilege on the schema.

The required Phase 28 form is:

```text
python -m app.clinical_grants --expected-database ISOLATED_DB --schema DEDICATED_SCHEMA --confirm-isolated \
  --workspace WORKSPACE_ROLE --worker WORKER_ROLE --publisher PUBLISHER_ROLE --projection PROJECTION_ROLE
```

`DATABASE_URL` (or `DATABASE_URL_FILE`) must point to an owner connection for the same disposable loopback database.
The command is idempotent and applies only the explicit grants in `app.clinical_grants.GRANTS`; it does not create
roles or passwords, revoke inherited privileges, alter ownership, or run migrations. Do not run it against a
production or shared database.

## Verification

The PostgreSQL role regression reapplied grants, verified database/schema mismatch refusal, verified owner-only
behavior and missing-object refusal, and checked effective permissions under each runtime role. The focused set
passed as part of the 25/25 Phase 28 imaging/association/workflow/grants selection. The complete backend regression
passed 456/456 executed tests. No grants were applied to a live, shared, or production target.

The updated operator procedure is in [phase-9b-database-security.md](phase-9b-database-security.md).
