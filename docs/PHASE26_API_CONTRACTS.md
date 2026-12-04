# Phase 26 API contracts

In authenticated mode the real main app's OpenAPI advertised 80 paths with the research catalog flag, including three additional `/research` paths. All three required the existing `WorkspaceSessionCookie` scheme. The optional document profile was off in that snapshot, and `extraction/run` did not appear. The snapshot is stored locally outside Git in `D:/MedTwinAI-phase25/reports/phase26-research-openapi.json`.

Existing public authentication and registration paths keep their prior behavior. Research routes require the researcher role, permitted origin and loopback peer/Host. The optional document composition requires assigned clinician scope. The research request OpenAPI describes the envelope. The catalogue details expose the exact Pydantic schema for each input body. Existing document and review schemas are reused. No bearer-token scheme was added.

Use the tested [frontend handoff](PHASE26_FRONTEND_API_HANDOFF.md) and existing project handoff for concrete requests and responses.
