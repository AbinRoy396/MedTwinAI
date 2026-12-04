# Phase 24 Digital Twin and evidence workflow

The synthetic integrated workflow records an original manual history event and a correction as separate history
entries, then verifies only the current event is included in current manual history. It publishes a clinician-
corrected synthetic laboratory candidate and verifies the longitudinal evidence projection includes the publication
receipt and specimen context. It also confirms a clinician-confirmed imaging metadata association is represented in
the evidence view.

The test checks that reading the evidence/report projection does not rewrite the saved Twin JSON and that no legacy
prediction row is created. These are synthetic integration assertions, not claims about production route
availability. The evidence and clinician-report routers still require explicit service construction and remain
unmounted from the ordinary app.

Source and executable evidence: [patient_evidence_view.py](../backend/app/patient_evidence_view.py),
[manual_clinical_entry.py](../backend/app/manual_clinical_entry.py), and
[test_phase18_master_workflow.py](../backend/tests/test_phase18_master_workflow.py). The focused test file plus API
contract tests passed **8 tests**.
