# Phase 23 frontend handoff

No frontend source was modified. The current app's OpenAPI contains 77 paths / 83 operations under the environment used for the audit. It has no OpenAPI cookie security scheme even though `workspace.authorize` enforces the `medtwin_session` cookie. The browser must use the configured origin and send credentials; do not treat absent OpenAPI security metadata as public access.

## Currently visible API

Existing workspace and patient-owned access routes, history, Digital Twin, medication context, and legacy prediction routes are mounted. Legacy model responses are not clinical validation: real-data artifacts are marked unvalidated and require clinician review; sepsis/stroke responses are explicitly synthetic demonstrations.

The current OpenAPI did **not** contain the secure document/medical-file API, isolated longitudinal evidence, unified clinician report, scan-association endpoints, or the seven-feature heart research benchmark. `MEDTWIN_DOCUMENT_API` was unset, and Phase 23 did not change it. Although corresponding Python routers and test fixtures exist, they are not frontend-callable now.

## Research output status

No Phase 22 checkpoint is registered or callable. No new research endpoint or response schema was added. Display existing backend readiness as blocked/unavailable where applicable; do not connect an offline checkpoint to the legacy `/predict/*` or image endpoints. Keep synthetic sepsis/stroke outputs unmistakably demo-only.

## Candidate future contract (not mounted)

For planning only, the test-only heart benchmark accepts exactly seven strict JSON numbers: `age`, `sex`, `cp`, `trestbps`, `chol`, `fbs`, and `restecg`. Unknown keys are rejected with 422. Its test response includes `model_id`, `artifact_version`, `feature_contract`, `benchmark_positive_class_score`, `benchmark_class_positive`, `threshold`, `evidence_status`, `clinical_validation`, and `outcome`. It describes a retrospective angiographic label and is not future risk or clinical inference. Do not call it until the backend owner mounts and approves the router.

## Workflow status

The test app's synthetic workflow verifies clinician-reviewed document corrections, publication, scan/report metadata association, correction-aware timeline output and unavailable-model reporting. That is a backend test capability, not a production frontend workflow. The response and route details are recorded in [API contracts](PHASE23_API_CONTRACTS.md) and [end-to-end validation](PHASE23_END_TO_END_VALIDATION.md).
