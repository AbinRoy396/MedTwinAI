# Security and privacy audit

The audited boundary includes role and session tests, patient-level routing, patient-scoped research consent, review and audit routes, document validation, signed configuration paths, export checks and binary artifact verification. Existing design and test pointers are in docs/security-deployment-hardening-phase-7b.md and docs/PHASE29_SECURITY_AND_ACCEPTANCE.md. The new experiment paths read public sources and use synthetic API state in a temporary directory.

npm production audit flagged one moderate and two high findings. The dependency paths include Next.js transitive PostCSS and source-map-js. npm proposes a major Next.js upgrade for one chain. The current run did not establish browser and build compatibility for that upgrade. Track the advisory findings before any externally accessible deployment. Artifact checksum matching assumes the manifest or deployment digest is trusted. Joblib files from untrusted sources must not be loaded.

PostgreSQL-specific authorization, browser sign-out, deployment TLS, external secret rotation, audit retention and real-data export controls were not reverified on Windows. Existing sensitive local configuration was left unread. A formal privacy and regulatory assessment remains pending.

