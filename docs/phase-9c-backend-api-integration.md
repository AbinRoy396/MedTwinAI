# Phase 9C backend API integration

[ClinicalApiAdapter](../backend/app/clinical_api_adapter.py) binds Phase 7A transport DTOs to the existing authorized
PostgreSQL readers. Its observation operation returns a signed-cursor page. Its evidence operation returns longitudinal
state, trend context, medication reconciliation and safety, model readiness and evidence limitations from one snapshot.
Its comparison operation validates supplied options and uses the same snapshot boundary. Existing read and comparison
projections retain their explicit allowlists. No new clinical logic or inference was added.

| Route or interface | Actual state |
| --- | --- |
| Workspace login, patients, medical history, legacy Twin and medication safety | Existing mounted routes with unchanged contracts |
| Document upload, status, original, candidates and review | Existing disabled /v2 route definitions. Verified in isolated FastAPI tests only. |
| Verified observations, evidence and comparison | Unmounted typed adapters. No synthetic production mount or environment switch. |
| Twin state, trends, reconciliation, safety and readiness | Typed sections of one evidence response, also unmounted. |

The adapter accepts session identity only from its boundary and reuses clinician role, assignment, clock-based expiry
and patient checks. The request body limit is 32,768 bytes before JSON parsing. Existing pagination validates its
scope, limit and signed cursor. The adapter provides a sanitized error mapping, including invalid cursor and 503 for
unknown failures. An eventual HTTP mount needs early streaming limits, rate-limiter integration, approved origin and
cache handling, and an authorization and security review of the specific route set. The adapter introduces neither an
HTTP route nor a new permission. Direct requests to a disabled production route still cannot reach the service.

The focused transport, security, OpenAPI and PostgreSQL authorization run passed 24 tests, 0 failed, 0 skipped,
35 warnings. It included actual migrated receipt and snapshot reads, cross-patient refusal, role and token rejection,
assignment revocation, malformed inputs, invalid document IDs, sanitized errors and blocked model readiness.
See the [frontend integration handoff](frontend-backend-integration-handoff.md) for examples.
