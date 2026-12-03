# Backend API integration, Phase 7A

Added offline Pydantic contracts and allowlisted projection adapters for internal clinical services. History and
document transport contracts were reused. No new routes were mounted. The [frontend
handoff](frontend-backend-integration-handoff.md) lists status, schema sources, examples and error semantics.

Contract tests checked existing OpenAPI, confirmed absent routes with feature gates disabled, and validated the
document router's test-only OpenAPI, JSON round trips, request bounds and redacted output. The focused contract,
document, security and PostgreSQL comparison run passed 31 tests, with 0 failures, 0 skips and 35 warnings.
The regression run at the end of the work covers the Phase 7A code again. Phase 7B may proceed independently of
frontend review. HTTP activation, deployment authorization and frontend integration remain gated.
