# Clinician walkthrough

For a fresh demonstration database, follow [setup](V12_VERIFICATION.md) through migration and build, then run `python scripts/verify_live_twin.py --disposable --provision-only` in the activated demo environment. Choose a temporary password at the private prompt. Save the generated reviewer username and start both servers. Visit http://localhost:3373 and use that account. Its assigned synthetic profile has five eGFR observations and no ALT series. This is a convenient way to demonstrate both sufficient and insufficient data. The automatic browser test uses separate random accounts.

1. Sign in as a clinician reviewer and select an assigned patient, or as a verified doctor with an active records read grant.
2. Expand **Digital twin · Experimental trends**. Pick a measurement and check its unit. This reads dated digital twin vital signs. Medication safety fixture observations are separate.
3. Choose 30, 60, 90, 180 or 365 days. Specify a step of 1–90 days and sensitivity of 0.5–1.5. Use 1 for identical scenarios.
4. Choose **Compare and save**. The comparison stores the configuration and historical snapshot, even when data are insufficient. Three usable readings must span 60 days, with no repeated observation dates.
5. Use the projection date selector to inspect both estimates and bounds. The summary difference always refers to the final horizon. Open the table for exact values. White denotes observations, cyan baseline and violet the adjusted slope.
6. Saved comparisons are filtered by indicator. Use Older or Newer and select a timestamp to inspect that original snapshot. The saved settings above the chart describe that run. Form inputs apply to the next run.

This scenario modifies mathematical trend assumptions only. It does not estimate treatment effects or predict individual clinical outcomes.

## API example

Use the signed-in session. Send POST /digital-twin/{patient_id}/experimental-simulation with JSON

```json
{"indicator":"egfr","horizon_days":90,"step_days":30,"slope_multiplier":1.2}
```

An empty twin returns HTTP 200. The following is the complete output field for that case. Its parent also contains simulation_id, created_at, configuration, status, method_version and fingerprint.

```json
{
  "status":"insufficient_data","unit":"mL/min/1.73 m²","history":[],"excluded":0,
  "baseline":{"slope_per_day":null,"points":[]},"alternative":{"slope_per_day":null,"points":[]},
  "difference":null,"direction":null,"reason":"At least three observations spanning 60 days required",
  "disclaimer":"This scenario modifies mathematical trend assumptions only. It does not estimate treatment effects or predict individual clinical outcomes."
}
```

GET the same URL with ?indicator=egfr&limit=5&offset=0&order=desc for summaries. Append /{simulation_id} to the base URL for a saved result. A valid but unknown run under an authorized patient returns 404. Check sign-in for 401 and assignment or grant for 403. A 422 signals invalid parameters or too many readings.

For a reproducible demonstration with populated data, see [verification](V12_VERIFICATION.md).
