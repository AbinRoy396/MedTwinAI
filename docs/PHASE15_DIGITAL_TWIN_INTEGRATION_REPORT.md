# Phase 15 longitudinal Digital Twin evidence view

The isolated `GET /v2/patients/{patient_id}/longitudinal-evidence` route reads one authorized PostgreSQL snapshot with existing workspace locks. It presents the correction-aware manual history, committed laboratory projections and descriptive trends alongside current imaging metadata and the association history. It returns separate active event IDs. It uses the existing timeline, projection and publication stores. It never writes a Twin timeline or feeds research predictions into clinical evidence.

Manual events retain their recorded and observed dates. Reviewed document labs retain clinical precision, review and publication provenance. The projection now carries allowlisted specimen and method context from committed source evidence into the existing trend compatibility checks. The route keeps manual labs separate from their document-derived counterparts. It does not blend comparable-looking values when their methods, specimen or context are unavailable. Imaging summaries preserve recorded DICOM study dates when available without substituting upload time. Reviewed radiology statements are available in the companion report.

The combined PostgreSQL test checked manual correction history, corrected publication, serum context, confirmed imaging metadata, and equality of the stored Twin before and after report reads. Request limits, retention and authorization use the existing boundaries. Legacy Twin trajectories and unverified diagnoses are not promoted into evidence. Merging compatible manual and published trends requires a common acquisition contract and remains follow-up work.

[Frontend contract](FRONTEND_API_HANDOFF.md) · [Combined test](../backend/tests/test_phase18_master_workflow.py)
