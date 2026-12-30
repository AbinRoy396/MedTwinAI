# Scoped longitudinal simulation

8d7c919 adds version 1.4 summaries across ten indicators to existing patient snapshots. Prior values determine the reference mean and spread. Change and recent observations are descriptive. Missing or invalid timestamps are distinguished from usable history. Legacy snapshots remain readable. No migration or new treatment recommendation. See backend/tests/test_twin_simulation.py.

Synthetic daily profiles only, seed 510. Calibrate absolute residual radii on 100 profiles, measure on 100 others. No method won at every horizon with at least 90% coverage. Keep scenario displays separate from forecasts.

Days | Method | MAE | RMSE | Bias | Radius | Coverage
--- | --- | --- | --- | --- | --- | ---
7 | last | 1.585 | 2.075 | 0.164 | 3.17 | 0.85
7 | recent | 1.498 | 1.882 | -0.088 | 2.985 | 0.88
7 | ema | 1.594 | 2.003 | -0.06 | 3.2 | 0.9
7 | ridge | 3.145 | 3.664 | -0.053 | 5.536 | 0.9
30 | last | 3.319 | 3.828 | 0.564 | 6.543 | 0.93
30 | recent | 3.317 | 3.788 | 0.312 | 6.491 | 0.97
30 | ema | 3.492 | 3.976 | 0.34 | 6.557 | 0.94
30 | ridge | 6.108 | 6.821 | 0.593 | 10.293 | 0.93
60 | last | 5.165 | 5.89 | 1.162 | 10.082 | 0.97
60 | recent | 5.111 | 5.858 | 0.91 | 10.422 | 0.98
60 | ema | 5.204 | 5.917 | 0.938 | 9.999 | 0.97
60 | ridge | 9.328 | 10.329 | 1.512 | 15.928 | 0.99
90 | last | 5.051 | 5.844 | 1.212 | 9.029 | 0.92
90 | recent | 4.949 | 5.685 | 0.961 | 8.791 | 0.91
90 | ema | 4.829 | 5.568 | 0.988 | 8.584 | 0.88
90 | ridge | 9.487 | 10.621 | 1.883 | 14.803 | 0.88
180 | last | 4.962 | 6.05 | 0.888 | 9.303 | 0.91
180 | recent | 4.988 | 6.142 | 0.636 | 8.648 | 0.83
180 | ema | 5.146 | 6.3 | 0.664 | 9.178 | 0.86
180 | ridge | 15.349 | 17.131 | 2.52 | 23.703 | 0.87

## Durable replay and missingness stress

Migration 019 stores scoped revisions with server acceptance time and optimistic version checks. The service requires an encounter ownership resolver. No public write route. Baselines now include median absolute deviation, bounds, prior slope and irregular observation rates. Scenario changes are descriptive.

[Stress results](../ai/evaluation/v5/forecast_stress.json) use 2,800 training and 1,400 calibration profiles, then 500 new profiles per family. Seeds 811–814. Noisy shift was excluded from training and calibration. All predictors see only days through zero. Median of five and Extra Trees reduced aggregate MAE at every horizon. All methods missed nominal 90% coverage on some horizons. No runtime change.

## Authenticated research encounter workflow

Migration 020 binds server-issued research encounter UUIDs to patient ownership. Users with active clinician sessions and relevant patient grants can create a research stream, append observations, correct or withdraw a reading, retry the same request and reconstruct an accepted-time snapshot. Mutations are audited in the same transaction. The dashboard exposes UUID-based reopen and historical replay. Research streams do not amend live clinical records. Local browser fixtures test conflict handling. The API tests independently exercise the server contract.

The [adaptive interval study](V5_FORECAST_ADAPTIVE.md) compares fresh 3,200 point-training, 1,600 scale-training, 1,600 calibration and 5,000 evaluation profiles. Under novelty withholding the available fraction is 83.7%. Coverage was 87.4%, 88.5%, 87.1%, 87.5% and 86.3% from seven to 180 days. The required 90% gate failed. No runtime candidate promoted.

## Discovery and exact version replay

Authenticated journal discovery lists only research encounters owned by the selected patient and available through a cutoff. Revision history pages provide source, reference, measured, recorded and accepted times with no-store response headers. The snapshot accepts an optional exact revision limit. Replaying an earlier revision remains deterministic when acceptance timestamps tie. Prior-range flags and percentage changes are descriptive. Forecast overflow or unrepresentable timestamps cause unavailable output or exclusion.

[Conditional quantile protocol](V5_FORECAST_CQR.md) and [fresh synthetic results](../ai/evaluation/v5/forecast_cqr.json) retain the unchanged 90% gate. The selective stratified candidate covered 82.9%, 89.0%, 90.4%, 87.4% and 83.3% across the five horizons at 87.1% availability. No runtime changes to the forecasting method.

## Multi-scenario comparison and mixed-family uncertainty

The journal snapshot now accepts up to five different trend multipliers alongside its primary settings. The server authorizes and reads one bounded revision history before running all comparisons. The dashboard exposes comparative trend assumptions. The exact revision replay remains read-only and uses the same observations and cutoff.

Fresh synthetic results use 2,000 training, 1,200 calibration and 2,750 evaluation profiles including delayed jumps. The previous exposed shift families are now in training and calibration. The delayed jump is new and has no advance signal in observed history. No withholding in this experiment.

Days | Persistence MAE | Quantile MAE | Overall coverage | Delayed jump coverage | Width
--- | --- | --- | --- | --- | ---
7 | 2.629 | 1.888 | 0.924 | 0.968 | 8.026
30 | 3.254 | 1.982 | 0.916 | 0.996 | 10.063
60 | 4.930 | 2.962 | 0.838 | 0.000 | 11.370
90 | 5.235 | 3.055 | 0.815 | 0.000 | 10.569
180 | 6.077 | 3.235 | 0.812 | 0.000 | 12.512

Point error and interval score improved and widths were no worse than persistence overall. Delayed jumps had zero coverage at 60, 90 and 180 days. The coverage gate failed. No runtime promotion. [Full study](V5_FORECAST_SHIFT_MIX.md).

## Encounter evidence and state-space study

The authenticated encounter evidence endpoint returns accepted and withheld observation counts, missing modalities, withdrawn and superseded entries and revision-bound chronology. The journal exposes the inventory in its research interface. Fusion remains unavailable. This is bounded journal evidence, and clinical longitudinal outcomes and independently linked multimodal data remain external dependencies.

The prespecified robust local-level state-space study used fresh synthetic samples (800 training, 800 tuning, 1200 calibration, 2700 evaluation). MAE at 7/30/60/90/180 days was 1.347/2.440/4.508/4.391/5.456; coverage .910/.899/.804/.795/.803. Point error and interval score improved, but width and coverage gates failed. No runtime promotion. See V5_STATE_SPACE_STUDY.md and state_space.json.

The repeated evidence-inventory action now retains the historical snapshot's revision and cutoff. The browser regression verifies two consecutive requests have the same parameters. The isolated authenticated PostgreSQL/replay suite passed 46 tests. The authenticated browser CI scenario now exercises login, prediction, explanation, journal ingestion, scenario comparison, evidence inventory, export, logout and saved-encounter recovery.

The journal snapshot response includes a versioned SHA-256 fingerprint of committed revisions and a separate fingerprint of cutoff and scenario settings. The export serializes the same response. Historical fingerprints reproduce after corrections and withdrawals. The PostgreSQL migration forbids in-place updates. Original source-document hashes remain unavailable for journal inputs. Offline scoped tabular, longitudinal, ECG and image encoders validate shapes, timestamps and finite values and report modality masks. The fixture contract does not authorize multimodal inference.

## Versioned research representations

Encoder `encounter-representation/2` has fixed tabular, longitudinal, ECG and image dimensions. It also supports a caller-declared medication code vocabulary with five values per code (documented exposure, active at cutoff, dose in mg, oral route, and days since start) and a declared history vocabulary with two values per code (documented condition and days since onset). Missing codes have zero values **and false feature masks**; absence is never interpreted as a verified negative. Unknown codes, unsupported units or routes, missing time zones, future event dates, invalid dose values and ambiguous patient or encounter scope fail closed. A caller may supply a bounded technical quality score; unknown quality remains null and no clinical signal-quality claim is inferred. Each present modality includes source/reference and observation/availability timestamps. ECG and image inputs remain offline research inputs and cannot enable diagnosis or fusion.

The authenticated read-only `/digital-twin/{patient_id}/experimental-encounters/{encounter_id}/representation` endpoint encodes only accepted research journal observations. It enforces patient and encounter access, accepted-time and optional exact revision cutoffs, documented units and duplicate-date exclusion. Tabular features have per-field missing masks. The longitudinal three-value representation is eGFR observation count, measured span in days and latest measured value; it appears only with at least two unambiguous dates. Medication, history, ECG and image stay masked because this journal does not hold independently linked records of those kinds. The endpoint returns `fusion_available: false` and `diagnostic_approval: false` with a private no-store header. It is a research representation, not a risk score or treatment recommendation.
