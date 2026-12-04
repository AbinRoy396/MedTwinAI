# Phase 26 route integration

The default FastAPI application preserves its existing workspace and patient endpoints. The Phase 24 cookie OpenAPI scheme and clinical activation blocks remain in place. Two independent local profile flags compose actual routes. See the local frontend handoff for contracts.

- `MEDTWIN_LOCAL_RESEARCH_CATALOG=1` mounts the catalogue and gated researcher inference.
- `MEDTWIN_LOCAL_DOCUMENT_WORKFLOW=1` mounts document/file, extraction, association, longitudinal and report routes on an authenticated secure-cookie non-root POSIX service with `MEDTWIN_LOCAL_RESEARCH_DATA_ONLY=1`. It needs an absolute service-owned private storage root, separate hex storage and cursor secret files, separate least-privilege database accounts in one dedicated loopback PostgreSQL schema, and current migrations.
- `MEDTWIN_LOCAL_DOCUMENT_PUBLICATION=1` additionally enables the reviewed writer in that isolated local profile. This requires a separate publisher secret and role. No automatic worker or clinical inference is enabled.

The configured profile verifies grants before mounting. DSNs must use one local PostgreSQL database and no URL overrides. Dedicated schema selection can be set on the database roles. Use the existing grants tool after the projection grants update. Worker, projection and publisher DSNs use their existing `_FILE` secret names. All local routes check request peer and Host. Keep the server bound only to loopback and do not reverse proxy these routes.

The HTTP test composition used HTTPS test URLs, temporary PostgreSQL, synthetic fixtures and real POSIX private storage on WSL. It did not verify a TLS certificate. Production role/volume/encryption deployment approval remains an independent blocker. No automatic Twin or medication mutation was mounted.

A second WSL smoke test used the configured main app, a fresh dedicated schema and separate logged-in workspace, worker, publisher and projection roles. Login, report, OCR via the admitted worker, review, publication and corrected evidence retrieval passed. The attempt exposed the missing workspace append grant for the existing patient-access audit ledger. The grant now allows INSERT only and the preflight rejects inherited UPDATE, DELETE or TRUNCATE. Configuration was exercised through ASGI HTTP requests. Network TLS and operator deployment approval remain unverified.
