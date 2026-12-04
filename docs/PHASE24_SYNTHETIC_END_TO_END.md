# Phase 24 synthetic end-to-end verification

The existing PostgreSQL integration test was rerun without patient data. It:

1. Creates correction-aware manual synthetic history entries.
2. Uploads and extracts a synthetic lab-report PDF, corrects the candidate as a clinician, and publishes it.
3. Ingests a synthetic DICOM file and extracts a synthetic radiology report.
4. Confirms a scan/report association through a clinician decision.
5. Reads the evidence view and verifies current manual IDs, published lab receipt, specimen context, and confirmed
   imaging metadata.
6. Calls the test-mounted heart benchmark with its exact seven-field request; an unsupported extra feature receives
   422.
7. Reads the test-mounted clinician report and verifies seven model-readiness entries, reviewed radiology text,
   missing medication context, and a 404 for another synthetic patient.
8. Confirms the saved Twin was not rewritten by the read projection and no legacy prediction was created.

The complete `test_phase18_master_workflow.py` and `test_clinical_api_contracts.py` selection passed **8 tests**.
These routers are test-mounted only; this result does not mean they are callable in production or through the
standard frontend API.
