# Phase 23 synthetic end-to-end workflow

`backend/tests/test_phase18_master_workflow.py` ran against the disposable PostgreSQL 16.16 database: **2 passed**. All records and actors were synthetic.

The integrated test constructed a test-only app and exercised:

1. A patient-bound synthetic Twin with an original allergy record and a correction; the correction-aware manual history retained both versions and marked one current.
2. A synthetic lab PDF, extraction to draft candidate, clinician correction, and publication to the immutable clinical lab ledger.
3. Synthetic DICOM medical-file upload and a radiology report with a synthetic Study Instance UID; a clinician-confirmed metadata association was recorded.
4. Longitudinal evidence read showing specimen context, committed laboratory event, correction history and association state.
5. Test-only research heart inference with the seven-field contract; an unsupported extra feature was rejected with 422.
6. Unified clinician report assembly, including all seven model-readiness entries and reviewed radiology statement.
7. Cross-patient access rejection (404), unchanged stored Twin, and no legacy `medtwin_predictions` record created by the isolated research endpoint.
8. A separate live OCR PostgreSQL integration required correction before lab publication and verified the prescription candidate could not publish into active medication state.

The test explicitly verifies isolated router behavior; it also asserts the research and document-related routers remain absent from the normal app OpenAPI. These features remain unmounted, not end-to-end production endpoints. No real clinical records, real scan findings, or medication changes were created.
