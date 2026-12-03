# MedTwinAI academic release architecture

MedTwinAI is an academic healthcare AI research prototype for synthetic workflows on loopback. The academic release exercises how EHR-like data, benchmark predictions, catalog checks, and review can coexist in one auditable interface. Clinical validity remains unestablished.

| Component | Implemented responsibility |
| --- | --- |
| Next.js and React | Synthetic import, observation and condition history, benchmark inputs and explanations, medication findings, clinician review, role-specific research views, and JSON export. |
| FastAPI workspace | Cookie sessions, role and patient assignment checks, purpose-specific research consent, validation, status-labeled prediction and assessment endpoints, and request auditing. |
| PostgreSQL 16 | Persistent synthetic patient profiles and timelines, predictions, append-only review revisions, consent and assignment state, and authenticated retry records. Patient-scoped transactions coordinate writes with audit insertion. Bulk imports use a workspace-wide lock. |
| Local JSON demo | Explicit opt-in loopback storage. Cross-process locking and atomic writes support the unauthenticated synthetic demonstration. Authenticated research and retry persistence require PostgreSQL. |
| Model serving | Five public benchmarks with unvalidated evidence status, and two synthetic demonstrations. The release verifies packaged artifact bytes against the release manifest before deserialization. ECG and chest X-ray checkpoint checks use an optional Torch CPU runtime. |
| Medication safety | Versioned prototype catalog, chart-preserving assessments, a separate hypothetical endpoint, and explicit unsupported or disabled screening notices. |
| Standalone research tools | Loopback-only Digital Twin and inference entry points. Approved artifacts and synthetic experimental scenarios are separate from workspace chart writes. |

The clinical workspace records observations and explicitly requested predictions as distinct historical events. Experimental simulation results do not overwrite observations or imply treatment effects. Research access returns pseudonymous IDs, selected measurements, and relative days. The PostgreSQL detail handler rechecks authorization after acquiring the patient lock. An already delivered response remains outside the revocation boundary.

Compose publishes the frontend, backend and database on loopback. The backend's internal container listener serves a published loopback port from an isolated container network. UID/GID 10001 runs the service, the root filesystem and model directory are read-only, and the state volume is writable separately. Use the isolation test in the release checklist to verify effective permissions.

[Installation and checklist](releases/0.2.0-academic.1.md) · [Registry](../ai/models/registry.json) · [Research evaluation](evaluation_reports/research_evaluation.md)
