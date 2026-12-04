# Phase 26 clinician report

The local profile mounts `GET /v2/patients/{patient_id}/clinician-report`. It uses the same authorized evidence capture as the longitudinal view and includes reviewed radiology, reconciliation, medication safety, model readiness and explicit limitations. The profile adds no research-model scores to reports. The test checked the requested patient's identity and medication safety fields, and denied an unauthenticated call and cross-patient read.

The view is read-only except for a scoped append-only workspace audit event. Unreviewed extraction stays in scoped document review. The frontend can present results with the existing provenance and missingness semantics. PDF export is outside the new route.
