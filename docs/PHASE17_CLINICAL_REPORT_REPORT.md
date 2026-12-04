# Phase 17 unified clinician report

The isolated `GET /v2/patients/{patient_id}/clinician-report` route presents the longitudinal evidence view with reviewed radiology statements, medication reconciliation, existing medication rule findings and limitations, and seven research readiness assessments. It returns a structured report using the same transaction and source snapshot as the longitudinal evidence view. Report reads are audited. The report preserves source IDs, reviewer identity, original and corrected laboratory results, correction links and association decisions.

The report surfaces legacy medication evidence and terminal document mentions through the existing reconciler. Accepting a mention does not activate or change a course. The response presents evidence gaps and the rule engine's coverage limits. Phase 11 manual records remain clinician-recorded and are visible in history. The report does not promote them to separately verified facts for rule execution. Hepatic context remains explicitly unavailable in this reconciliation path, and a missing alert does not establish safety. The report includes model readiness rather than saved research predictions. The heart benchmark score is independently requested and is not appended to the clinician report. Urgent assessment must not wait for a research inference.

The combined PostgreSQL test exercised role and patient scope, committed correction provenance, historical manual entries, reviewed radiology, safety gap output, and seven readiness records. The report does not render PDF exports or assign treatment.

[Frontend contract](FRONTEND_API_HANDOFF.md) · [Combined test](../backend/tests/test_phase18_master_workflow.py)
