# Experimental digital twin forecasting (v1.2 groundwork)

This feature is **not** a clinical predictor. It extrapolates existing eGFR laboratory measurements using the median of pairwise slopes, then draws an **illustrative, uncalibrated** residual band. No medication effect, disease progression mechanism, physiological simulation, or causal what-if outcome is modeled.

## Endpoint

`POST /digital-twin/{patient_id}/experimental-forecast`

JSON body: `{"horizon_days":90,"step_days":30,"slope_multiplier":1.0}`

The existing workspace authorization and patient access decorator apply. The endpoint reads the same persisted longitudinal twin as the existing timeline API; it does not change medical records. At least three eGFR readings across 60 days are required. Units must be `mL/min/1.73m2` or `mL/min/1.73m²`. Duplicate calendar dates, missing values and insufficient history return `insufficient_data`. A multiplier between 0.5 and 1.5 is **slope sensitivity analysis**, not a treatment simulator.

The result returns dated estimates and illustrative lower/upper bands. Do not describe these as confidence intervals or clinical risk predictions.

## Testing and release

Run `python -m pytest backend/tests/test_twin_forecast.py -q`, full backend regression, PostgreSQL integration and browser checks. These have **not yet been executed for this branch**. Further work for v1.2: UI visualization, durable simulation run records, backtesting on held-out longitudinal cohorts, model calibration and external validation. Clinical accuracy cannot be established from synthetic tests.

## Additional research indicators

The companion endpoint `POST /digital-twin/{patient_id}/experimental-indicator-forecast` accepts the same horizon, step and slope controls plus an `indicator`. Supported trends:

- Diabetes: `glucose` (mg/dL), `hba1c` (%)
- Heart disease research context: `blood_pressure_systolic` (mmHg), `ldl_cholesterol` (mg/dL)
- Liver disease research context: `alt` and `ast` (U/L), `bilirubin` (mg/dL)
- Pneumonia research context: `oxygen_saturation` (%), `respiratory_rate` (breaths/min)

These are **measurement trends**, not predictions of diabetes, heart disease, liver disease or pneumonia progression. No medication effects or causal treatment scenarios are modeled. Stroke and sepsis forecasting are intentionally excluded because acute events cannot be represented responsibly by this trend extrapolator.

The API rejects unsupported indicator names and incompatible measurement units; it requires three readings spanning at least 60 days. Both endpoints inherit the existing digital-twin workspace authorization. Run `python -m pytest backend/tests/test_twin_forecast.py backend/tests/test_twin_multidisease.py -q` plus the complete CI suite before merging. **No tests have yet been independently executed for this branch.**
