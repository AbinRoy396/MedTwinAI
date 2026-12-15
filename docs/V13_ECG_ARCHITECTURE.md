# Experimental ECG architecture

The clinician dashboard submits one recording for the selected patient. The API checks access before analysis, validates the signal in memory and saves one immutable result with its audit event. History follows recording time. Twin forecasts and medication decisions do not consume these measurements. The older imaging route /analyze/ecg is separate.

## HTTP contract

Use the existing authenticated workspace session. Paths below are relative to `/digital-twin/{patient_id}/experimental-ecg`.

| Method | Suffix | Purpose |
|---|---|---|
| POST | empty | Validate, analyze and store (201) |
| GET | empty | Newest first, limit 1–50, offset 0–100000 |
| GET | /{analysis_id} | Preview, metadata, quality, peak indices and measurements |
| GET | /{analysis_id}/classification | Withheld status and reason, null model version, no confidence |

See backend/app/ecg_api.py and the Upload schema in backend/app/ecg_signal.py. POST fields include format, recorded_at with UTC offset, sampling_hz, lead and unit. File inputs add waveform_b64. See the [guide](V13_ECG_USER_GUIDE.md) for supported files.

## Signal path

Processor qrs-energy-1.3.0-r2 also suppresses possible clipping when three or more plateaus at the same global maximum or minimum each last at least 20 ms. Repeated saturation can move detected peaks. Brief or asymmetric distortions can still pass, and quantized clean data can trigger abstention. The upload validator rejects dates outside the UTC conversion range.

1. Convert to mV. Reject invalid timing, length, range or samples. Suppress measurements for peak-to-peak range below 0.08 mV, constant stretches of at least half a second or jumps over 3 mV.
2. Apply third-order zero-phase Butterworth bandpasses at 0.5–40 Hz then 5–20 Hz. Average squared first differences over 100 ms. Reject weak band energy or high median energy relative to the 98th percentile.
3. Find maxima above 16% of that percentile at least 280 ms apart. Refine within ±90 ms to the largest absolute deflection in the first filtered signal. This borrows ideas from [Pan and Tompkins](https://pubmed.ncbi.nlm.nih.gov/3997178/). It operates offline and uses different thresholds.
4. Require six peaks, boundary gaps at most two seconds, RR intervals within 250–2000 ms and median peak magnitude at least 0.08 mV. Failure clears peaks and measurements. These engineering thresholds can reject real rhythms and accept periodic artifacts.
5. Divide 60 by mean RR in seconds for rate. Report RR series, mean and median in ms. With at least 60 seconds and 40 intervals also compute sample SD and root mean squared successive differences. Intervals include any ectopy and detection errors. No normal-beat adjudication, PR, QT or QRS duration estimation is performed.

Migration 016_ecg_analyses.sql stores results including a JSONB preview of extrema in up to 1,800 blocks plus detected samples. The viewer uses original sample indices for time. Zoom cannot recover omitted data. [Security](V13_ECG_SECURITY.md) covers retention. [Evaluation](V13_ECG_EVALUATION.md) explains why the classifier runs only in a research script.
