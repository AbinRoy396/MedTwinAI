# Phase 24 document workflow status

Document routes are not active in the standard application because `MEDTWIN_DOCUMENT_API` was unset for the Phase
24 OpenAPI audit. The existing builder, schemas and persistent integration remain available for controlled
deployment after service configuration and approval; this phase did not bypass the feature flag.

The existing synthetic PostgreSQL workflow in
[test_phase18_master_workflow.py](../backend/tests/test_phase18_master_workflow.py) covers document upload,
extraction candidate correction, clinician publication, binary medical-file ingestion, and scan/report metadata
association. The test verifies an accepted lab correction becomes a committed evidence receipt; the original OCR
candidate is not itself treated as published evidence. A second workflow test confirms isolated routes remain
unmounted from the ordinary app.

No new OCR was run in Phase 24 and no real patient documents were processed. The last measured synthetic OCR
results are from [Phase 23](PHASE23_OCR_VALIDATION.md). Client integration must wait for approved service mounts,
authentication, file limits, error mapping, and clinician-review UI contracts.
