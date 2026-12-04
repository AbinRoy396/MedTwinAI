# Phase 26 Digital Twin integration

The local profile mounts the existing correction-aware longitudinal evidence view under `GET /v2/patients/{patient_id}/longitudinal-evidence`. It reads already committed labs with provenance, manual history, trends, scan association metadata, effective times and units under a patient-scoped snapshot. The integration test obtained the corrected value only after publication. The same auth and assignment checks govern the view and document routes.

The projection role remains read-only. It gains narrowly scoped scan metadata reads. A separately authorized workspace transaction writes the evidence-view audit row before returning data. Existing projection immutability restrictions remain. No research outputs are appended to verified evidence or stored Twin state.
