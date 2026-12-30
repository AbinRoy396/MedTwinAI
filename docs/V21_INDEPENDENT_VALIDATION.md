# Independent validation verdict

No untouched confirmation was opened. The [source audit](V21_DATASET_ACQUISITION.md) identified reused datasets and no eligible independent panel. Keep the [predefined policy](../scripts/v167_policy.py). The 20 usable comparisons and 6 prior subject-separated benchmarks remain historical. All 28 original hashes matched, with new estimator calls only for the seven previously load-only artifacts.

## Table D

Measure | V2 | V2.1
---|---:|---:
Hash and load checks | 28 | 28
Estimator prediction path exercised | 21 | 28
Technical PASS, including limited probes | 21 | 25
Numerical PASS / FAIL / BLOCKED | 6 / 14 / 8 | 6 / 14 / 8
Independent PASS / FAIL / BLOCKED | 0 / 14 / 14 | 0 / 14 / 14
Accepted replacements / independently covered tasks | 0 / 0 | 0 / 0

New synthetic two-row boundary fixtures verify shape, finite normalized probabilities, repeated inference and predicted class correspondence. Models 7,15,17,18 passed that limited interface test. Model 7 receives a fabricated feature vector only for execution, never a pair of unrelated patient records. No medical labels, accuracy, calibration or clinical coverage follow from these tests. Model 6 retains its earlier unverified five-output probe.

Models 12-14 executed but remain technically blocked in this inventory. The archived code paired display labels with fitted probability columns by position. All three orders differ. Model 13 has no fitted minor class. The new [adapter](../ai/medication/verified_inference.py) maps probabilities by fitted class and refuses incomplete evidence. Frozen bundles triggered withholding in the direct test. The API returns 503 for that condition. The checksum-pinned training module remains unchanged and must not be called directly for inference. Historical medication probability-derived scores require review. No change to the standalone medication catalog or ECG withholding.

## Failed original pathways

[Prior diagnosis](V169_MODEL_RECOVERY.md), [controlled ablations](V2_STUDIES.md) and [device and calibration work](V2_EXPERIMENT_REGISTER.md) remain applicable. No new development labels or corrective evidence justify repeating those fits.

- 1,4,10 have degenerate operating behavior and poor ranking. CKD missingness alone ranked strongly. Retain coding and unit verification. 11 lacks liver sensitivity. The log transform did not improve ranking.
- 9 and 19 have Cleveland preprocessing concerns and adverse site transfer. Keep each site separate. The 23 cutoff saves seven false positives but adds two misses on an exposed panel.
- 3 needs compatible seven-label training and reference images. Model 25 has inadequate specificity and its challenger incurred 38 additional false positives after border masking. 26 misses positive ECGs. Screening retained 44 of the 45 challenger misses.
- 20 and 27 need independent timestamped endpoints and alert-burden assessment. Precision agreement alone cannot rescue poor ranking. 21 and 28 have different specificity and sensitivity failures. Under age 60, 28 missed all 37 prior-stroke positives and the challenger missed 32. No prospective interpretation.

See [Table A](V21_MODEL_RESULTS.md) and [existing calibration and subgroup evidence](V170_MASTER_PROGRESS.md). No target changes, new point estimates from repeated confirmation outcomes or selection on exposed data.
