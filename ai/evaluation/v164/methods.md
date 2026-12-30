# Provenance, leakage checks and reproducibility

Start with the [v1.6.3 environment and local inputs](../../../docs/V163_FINAL_AUDIT.md), including the six original private candidate binaries, private Phase22 prediction arrays and prior local ECG files. Their recorded hashes identify the exact candidates. A new fit cannot substitute for a missing binary. Set V164_PRIVATE outside the checkout (default D:/MedTwinAI-v164). The fetch command downloads public sources there. Retry it on partial downloads. Use the same Python environment for all offline commands.

~~~powershell
python -m scripts.v164_fetch
python -m scripts.v164 recovery stroke ecg repeat
python -m scripts.v164_report
python -m pytest backend/tests/test_v164.py -q
~~~

All 28 baseline files are checked before execution. The [source pins](../../../scripts/v164_pins.json) freeze the additional test sets on replay. [Environment and repeat results](reproducibility.json) record package versions and operating system. Candidate hashes bind to the recorded local build. Only aggregate outputs and digests belong in Git.

## Cohorts

- CKD, Pima and ILPD follow the v163 public loaders, eligibility, de-duplication and seed 42 stratified 75% development split. Exclude applicable Phase22 liver holdout predictors too. The original legacy artifacts were already evaluated on the full source. These development folds cannot establish independent recovery. Inspect [recovery.json](recovery.json) for URLs, hashes and ordered inputs.
- [UCI Heart Disease](https://archive.ics.uci.edu/dataset/45/heart+disease) uses one 303-row Cleveland development copy, all 13 predictors and disease severity above zero. External comparisons use processed.switzerland.data and processed.va.data with source chest pain coding preserved. Zero cholesterol or resting pressure is missing. Remove all within-site repeated predictor sets and exact cross-site matches including Cleveland. Two VA rows excluded. The sites were available to previous project benchmarking, so they do not constitute a blinded prospective test. No patient keys exist to verify person-level separation. Missingness, referral bias and case mix limit transfer.
- All seven rebuilds use five stratified folds grouped by exact features, seed 164. Mean imputation with missing indicators and standardization fit within folds. Refit once on development for evaluation and repeat separately to compare serialization. Fixed threshold 0.5. No site-informed changes. Class-weight variants for diabetes and liver are development-only sensitivity analyses.
- [CDC NHANES 2011–12](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2011/DataFiles/MCQ_G.htm) joins DEMO, BMX, BPQ and MCQ by unique SEQN. Include examined adults aged 20–80 with responses 1 or 2. Compare respondent keys against cycles H and I. Use the locked v1.5 and v1.6.3 estimators. The extra threshold is the largest retaining at least 90% sensitivity in five development-only out-of-fold predictions on cycle I training and validation (seed 163). This is an exploratory criterion chosen for missed-case analysis. It has no clinical authorization.
- [PTB-XL 1.0.3](https://physionet.org/content/ptb-xl/1.0.3/) uses 12 leads in mV at 100 Hz over ten seconds. Exclude all prior local raw subjects and waveform digests plus the full original benchmark. Shuffle fold 10 with seed 164, require one record per person, exclude empty diagnostic sets and simultaneous NORM and abnormal codes. Verify both file hashes, gains, layout, length, finite values and non-flat leads. All 256 selected records passed. Recheck prior development and holdout digests. The recorded digest hashes ordered concatenated header and waveform hash strings. This is a separate within-dataset cohort. Noise and gain perturbations retain the same subjects and labels.

## Uncertainty and repeatability

Accuracy intervals are percentile bootstrap estimates from 1,000 draws with seed 163. Resample one record per subject for ECG and stroke and rows for tabular results. Sensitivity and specificity use 95% Wilson intervals. Survey sampling weights, clustering and model selection uncertainty are excluded. Subgroups are descriptive. Comparisons use identical rows and frozen thresholds.

For each of rows 22–24, eight parallel inferences yielded multiple score hashes. Eight single-worker runs produced one hash per model. Differences of at most 2.23e-16 changed zero decisions, consistent with floating-point reduction order. The single-worker setting changes only an in-memory estimator. Each prior candidate serialized identically twice from the same loaded object, yet none matched its original bytes after a load/save cycle. Serialization therefore depends on object representation. This does not uniquely identify why previous refits differed. All seven new same-process repeat fits matched byte-for-byte with one thread. Cross-platform binary stability remains unproven. Score digests use contiguous array bytes, separate from file hashes.
