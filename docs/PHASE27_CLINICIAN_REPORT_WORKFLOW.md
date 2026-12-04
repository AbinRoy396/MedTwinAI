# Phase 27 clinician report workflow

`GET /v2/patients/{id}/clinician-report` (200) combines scoped laboratory, manual history, imaging metadata, reviewed radiology statements, reconciliation, medication safety context, and research readiness. Preserve missing, conflicting and unsupported evidence sections and limitations. Medication safety gaps are meaningful and must be rendered. The source report is JSON. No UI for rendering/exporting this v2 report exists. The existing workspace summary export is a different contract.

