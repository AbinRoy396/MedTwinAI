# Security and deployment hardening, Phase 7B

## Implemented and verified

- Workspace preflight now requires PostgreSQL major version 16 before consulting the migration ledger. It rejects a
  missing database, unsupported engine, or incomplete workspace ledger without running DDL or reporting credentials.
- Secret-file reads accept bounded regular files. The opened descriptor is checked and POSIX nonblocking open prevents
  a FIFO from stalling startup. Standard file-backed secret mounts remain usable. Target ownership, encryption,
  secret rotation and access policy require separate deployment verification.
- Existing document gates, request limits, PDF type/signature validation, scope and integrity checks, private files,
  parser failure handling, retention, transaction rollback and authenticated assignment are preserved. Existing
  security tests remain part of the final suite. No parser relaxation was added.

| Targeted verification | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Windows Python 3.12, PostgreSQL 16.13, runtime, lifecycle, parser and publication | 51 | 0 | 1 | 2 |
| Non-root WSL Ubuntu, Python 3.13, PostgreSQL 16, Bubblewrap, runtime and document deployment | 21 | 0 | 0 | 2 |

The Windows skip was the POSIX FIFO case, which passed on Linux. The Windows run covered interrupted publication
transactions and recovery on disposable schemas. The WSL run used the existing isolated worker, real private file
storage, revocation/authorization and database role probes. These runs overlap the final regression. They establish
local behavior under the tested settings only.

## Deployment dependencies

The checked-in Compose configuration publishes ports on loopback, marks the backend root read-only, uses a temporary
mount for scratch file writes and uses both workspace preflight and an HTTP health check. The Dockerfile sets a
non-root UID. Those are static observations. The Docker CLI was unavailable, so mounts, effective container identity,
health under orchestration, restart/recovery and target resource limits were not verified. The Compose environment is
a development setup, with no encrypted document volume or approved TLS identity.

Workspace migrations 001–005 are checked by the startup ledger. Document lifecycle, review, replay, publication,
provenance and receipt tables exist in the disposable test fixture only. The database owner must approve migrations,
constraints and indexes and prove least-privilege service grants. Grant append-only clinical events, provenance,
receipts and audit to the publisher in one transaction. Separate worker claim/status mutations from API, publisher
and projections. A plain read grant cannot satisfy current session/assignment locking reads. Require narrow approved
locking capabilities and re-test revocation. The [deployment foundation](deployment-foundation-phase-2d.1.md) and
[publication integration](clinical-integration-readiness-phase-2c.3a.md) specify the schema, grants and transaction
dependencies. The disposable role probes are capability checks, not a complete target-role configuration.

Managed distinct DSNs and HMAC keys, target TLS verification, encrypted storage and backups, secret rotation, retention
and worker lease recovery remain pending. Verify proxy/database access logs and error redaction with target roles.
All seven clinical model inference contracts remain blocked. Medication evidence still lacks durable course and context
contracts. Torch-dependent imaging remains unavailable on the tested Windows runtime.

## Verdict
The isolated synthetic rehearsal can proceed with its existing test-only schema. Production and target pilot deployment
remain blocked. Clinical feature gates remain disabled.
