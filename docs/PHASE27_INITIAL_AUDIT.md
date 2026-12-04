# Phase 27 initial audit

The Phase 26 reports describe seven research checkpoint replays and direct API verification. The Phase 27 starting tree contained uncommitted Phase 26 work. The baseline was run before the Phase 27 code changes.

FastAPI starts in `backend/app/main.py`. `workspace.py` owns sessions, origin checks, policy and audit dispatch. PostgreSQL migrations through 012 and `clinical_grants.py` define the role boundary. `local_document_workflow.py` composes private storage, local extraction, optional explicit publication and projection. `ai/ehr/_document_worker.py` handles PDF parsing and OCR. `research_routes.py` mounts a separate catalogue and optional isolated inference.

The initial live run found two defects. The workspace role lacked the ownership column read required for legacy patient listing and administrator assignment. After that fix, the report showed the manual medication entry in history while omitting it from reconciliation. Both were addressed within the backend.

