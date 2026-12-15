# Explainable digital twin trends · v1.2

[Walkthrough](V12_USER_GUIDE.md) · [Evaluation](V12_EVALUATION.md) · [Verification](V12_VERIFICATION.md)

This scenario modifies mathematical trend assumptions only. It does not estimate treatment effects or predict individual clinical outcomes.

## Measurements and implementation

The clinician dashboard uses the existing session and patient selection. A native SVG shows dated observations, baseline and adjusted estimates with illustrative bands. The date selector and text table provide keyboard access. Selection changes remount the patient panel. History is loaded only when expanded.

| Context | Measurement keys | Units |
|---|---|---|
| Kidney | egfr | mL/min/1.73 m² |
| Diabetes | glucose, hba1c | mg/dL, % |
| Cardiovascular | blood_pressure_systolic, ldl_cholesterol | mmHg, mg/dL |
| Liver | alt, ast, bilirubin | U/L, U/L, mg/dL |
| Respiratory | oxygen_saturation, respiratory_rate | %, breaths/min |

Only the twin vital series is used. The engines filter by type, timezone-aware timestamp, matching unit, finite value and configured bounds. No unit conversion or missing-value imputation occurs. The eGFR engine accepts the plain 2 and superscript ² forms. Multiple usable observations on the same date prevent estimation. At least three distinct readings spanning 60 days are required. Paired runs accept at most 1,000 eligible readings because pairwise slopes have quadratic cost.

## HTTP and storage

All paths are under /digital-twin/{patient_id}/ and require an authenticated assigned reviewer or a verified doctor with an active records:read grant. Patients, administrators and researchers cannot use these research endpoints. A run records a research artifact without amending clinical observations.

- POST experimental-forecast retains the eGFR response with estimated_egfr.
- POST experimental-indicator-forecast accepts the other nine keys and returns estimate.
- POST experimental-simulation calls the same engines and normalizes both outputs to estimate. The snapshot includes the valid readings, excluded count, comparison, model version and SHA-256 fingerprint over key, unit and valid history.
- GET experimental-simulation lists summaries, optionally filtered by indicator and sorted by creation time with UUID tie-break. Limit 1–50, offset 0–100000 and order asc or desc.
- GET experimental-simulation/{simulation_id} resolves a snapshot only under the authorized patient.

Migration 015_twin_simulations.sql uses the project forward migration ledger. Two indexes support general and indicator-specific history. Each row references the patient and requester. Patient deletion cascades. No independent expiry task is introduced. A write and its audit share a transaction. Session and assignment or grant are rechecked when accessing saved records. Never log request bodies, browser sessions or connection URLs. Use a disposable database for tests. Roll back via a verified pre-upgrade database backup since the migration runner has no down command.

All three POST endpoints require JSON numbers for numeric settings. Boolean values, strings and unexpected fields return 422. More than 1,000 qualifying readings return insufficient_data on standalone forecasts and 422 on paired runs. This bounds the pairwise slope calculation. Closing the dashboard panel clears the visible comparison and summary list. Reopening requests current history.

## Interpretation

A is the median of pairwise rates with a median intercept relative to the latest timestamp. B scales that slope by 0.5–1.5 and recomputes the intercept and median absolute residual. The projection grid always ends at the requested horizon. Estimates are bounded by the engine's configured range. The half-width is the larger of a measurement-specific floor and twice the median absolute residual plus one quarter of absolute slope times days. Bounds are clipped to the same range. These are heuristic display rules. No calibrated uncertainty, disease diagnosis, causal inference or treatment advice follows. Day differences compare rounded values at the endpoint. Stroke and sepsis are excluded.
