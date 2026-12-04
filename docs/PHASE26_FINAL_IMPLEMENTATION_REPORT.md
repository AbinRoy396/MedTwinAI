# Phase 26 final implementation report

Seven pinned research artifacts verified and replayed. The standard application remains gated. Explicit loopback profiles now mount research catalog/inference and authenticated document, evidence and reporting workflows. No model was retrained, checkpoint replaced, new dataset downloaded, frontend source changed, migration added or public deployment made.

## Verification

| Suite | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Pre-change Windows backend and Digital Twin with PostgreSQL | 450 | 0 | 16 | 39 |
| Final Windows backend and Digital Twin with PostgreSQL | 453 | 0 | 24 | 40 |
| Authenticated PostgreSQL workspace | 7 | 0 | 0 | 24 |
| Research HTTP and composed route tests with enabled checkpoint | 3 | 0 | 0 | 3 |
| Seven approved checkpoint synthetic replays | 7 | 0 | 0 | 2 |
| Non-root WSL OCR, composed routes and restricted roles | 5 | 0 | 7 | 3 |

The initial full run took 147.23 s and the final full run 142.97 s. Seven artifact tests and local OCR are opt-in and were exercised separately. The WSL run skipped the seven external model-artifact tests and the isolated ML run covered them. Backend modes use disposable loopback PostgreSQL. Recorded historical Phase 22 metrics replayed for all five models and the Phase 25 sepsis held-out metrics replayed unchanged. The additional frozen sepsis evaluation had AUROC .662, AUPRC .0157, and 3.51 false-alert hours per 24 label-negative observed hours. No clinical alerting or prospective claim follows.

The full real-user sequence still needs browser testing and one fixture covering patient creation, imaging and medication alongside OCR. A future incident stroke model requires authorized longitudinal data. Stronger clinical model claims require prospective evaluation, independent cohorts and calibration.

## File inventory

- Research adapters and detached worker: `ai/research_inputs.py`, `ai/research_worker.py`.
- Metadata registry: `ai/models/research_registry.json`.
- FastAPI: `backend/app/research_routes.py`, `local_document_workflow.py`, `main.py`, `workspace.py`, `document_routes.py`, `clinical_grants.py`, and `patient_evidence_view.py`.
- Offline evaluation: `scripts/phase26_preonset.py`.
- Regression: `backend/tests/test_phase26_workflows.py`.
- Existing progress, model evaluation matrix and frontend handoff updated under `docs/`. Phase 26 reports below.

[Initial audit](PHASE26_INITIAL_AUDIT.md) · [Registry](PHASE26_MODEL_REGISTRY.md) · [Research endpoints](PHASE26_RESEARCH_INFERENCE.md) · [Sepsis](PHASE26_SEPSIS_PREONSET_EVALUATION.md) · [Stroke validity](PHASE26_STROKE_TASK_VALIDITY.md) · [Route integration](PHASE26_ROUTE_INTEGRATION.md) · [Document integration](PHASE26_DOCUMENT_INTEGRATION.md) · [Digital Twin](PHASE26_DIGITAL_TWIN_INTEGRATION.md) · [Medication](PHASE26_MEDICATION_INTEGRATION.md) · [Clinician report](PHASE26_CLINICIAN_REPORT_INTEGRATION.md) · [OpenAPI](PHASE26_API_CONTRACTS.md) · [Synthetic workflow](PHASE26_END_TO_END_REPORT.md) · [Frontend handoff](PHASE26_FRONTEND_API_HANDOFF.md)

A configured-main-app WSL smoke test passed with distinct PostgreSQL roles and private storage. It verified authentication, a clinician report, synthetic PDF upload, actual OCR, correction, controlled publication and evidence retrieval. Workspace gained append permission for the existing access-event audit table and the preflight rejects audit mutation privileges. Projection remains read-only.
