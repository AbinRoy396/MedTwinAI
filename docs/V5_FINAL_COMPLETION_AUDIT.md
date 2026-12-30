# V5 completion audit

The [phase register](V5_MASTER_EXECUTION_TRACKER.md) maps 150 rows to 67 work items. Nine partial rows closed. Eight use verified prior work and one uses the new pinned diabetes experiment. In the original classification this leaves 36 completed including two owner exclusions, 95 partial and 19 blocked. No blocked row was promoted. The [54 remaining items](V5_REMAINING_EXTERNAL_REQUIREMENTS.md) describe the work still required. Engineering completion remains open.

[Change log](V5_COMPLETION_LOG.md) · [Tests and skips](V5_TEST_RESULTS.md) · [Installation](V5_INSTALLATION.md) · [Performance](V5_ENGINEERING_COMPLETION.md)

## Forecast challenge

Days | Persistence MAE | Median MAE | Trees MAE | Trees RMSE | Trees bias | Trees coverage | Width | Shift coverage
--- | --- | --- | --- | --- | --- | --- | --- | ---
7 | 1.739 | 1.677 | 1.348 | 2.165 | 0.007 | 0.822 | 3.788 | 0.274
30 | 3.047 | 2.986 | 1.767 | 2.933 | -0.035 | 0.835 | 5.068 | 0.342
60 | 3.831 | 3.751 | 1.900 | 2.986 | -0.008 | 0.838 | 6.336 | 0.448
90 | 3.869 | 3.532 | 1.752 | 2.797 | -0.016 | 0.857 | 6.176 | 0.566
180 | 5.020 | 4.940 | 2.077 | 3.300 | 0.029 | 0.831 | 6.849 | 0.364

No method qualified. [Forecast design and persistence](V5_DIGITAL_TWIN.md).

## Original evidence before and after

All 28 digests matched. Original scores carry forward without new independent scoring. The first number of each historical tuple is previous accuracy. The rest are sensitivity, specificity, AUROC, average precision and Brier. Dash means unavailable. Related study metrics are historical, never replacement approvals. Each decision is retain original with existing restrictions. Candidate column names only this cycle's development work. Explanation column concerns this cycle. No localization reference or causal validation. [Registry](../ai/evaluation/v5/model_registry.json) · [Attribution](V5_ATTRIBUTION.md).

ID | Original | Algorithm | Historical tuple | New independent accuracy | Candidate | Explanation | Technical | Numerical | Independent | Limitation
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
1 | release:ckd_model.joblib | HistGradientBoostingClassifier | 0.620 / 0.992 / 0.000 / 0.327 / 0.511 / 0.287 | — | — | No new original attribution | PASS | FAIL | FAIL | Generated renal training. Historical specificity zero
2 | release:ckd_public.joblib | Pipeline | 0.990 / 0.984 / 1.000 / 1.000 / 1.000 / 0.009 | — | — | No new original attribution | PASS | PASS | BLOCKED | UCI holdout lacks external subject reconciliation
3 | release:cxr_model_chexpert.pt | chest X-ray | 0.572 / 0.429 / 0.571 / 0.476 / 0.203 / 0.270 | — | — | No new original attribution | PASS | FAIL | FAIL | CheXpert multi-label endpoint. Border experiment addresses another task
4 | release:diabetes_model.joblib | HistGradientBoostingClassifier | 0.349 / 1.000 / 0.000 / 0.536 / 0.337 / 0.549 | — | Logistic refit | Linear SHAP on refit only | PASS | FAIL | FAIL | Generated development differs from the public benchmark
5 | release:diabetes_public.joblib | Pipeline | 0.719 / 0.776 / 0.688 / 0.824 / 0.696 / 0.170 | — | — | No new original attribution | PASS | PASS | BLOCKED | Pima cohort already exposed
6 | release:ecg_model_ptbxl.pt | ECG | 0.829 / 0.553 / 0.883 / 0.850 / 0.675 / 0.122 | — | — | No new original attribution | PASS | BLOCKED | BLOCKED | Five-label roster missing. Rhythm codes cannot supply negatives
7 | release:fusion_model_gbdt.joblib | HistGradientBoostingClassifier | — / — / — / — / — / — | — | — | No new original attribution | PASS | BLOCKED | BLOCKED | Missing paired modalities, timing and outcome
8 | release:heart_disease_benchmark.joblib | Pipeline | 0.802 / 0.762 / 0.824 / 0.835 / 0.712 / 0.153 | — | — | No new original attribution | PASS | PASS | BLOCKED | Cross-site linkage remains unresolved
9 | release:heart_disease_model.joblib | HistGradientBoostingClassifier | 0.934 / 0.929 / 0.939 / 0.992 / 0.991 / 0.036 | — | — | No new original attribution | PASS | FAIL | FAIL | Clinical coding and cohort shift require site checks
10 | release:liver_disease_model.joblib | HistGradientBoostingClassifier | 0.286 / 0.000 / 1.000 / 0.612 / 0.772 / 0.367 | — | — | No new original attribution | PASS | FAIL | FAIL | Generated liver training with uncertain lab equivalence
11 | release:liver_disease_public.joblib | Pipeline | 0.671 / 0.578 / 0.902 / 0.752 / 0.907 / 0.173 | — | — | No new original attribution | PASS | FAIL | FAIL | Historical recall shortfall. New operating point also loses sensitivity
12 | release:medication_adr_model.joblib | RandomForestClassifier | — / — / — / — / — / — | — | — | No new original attribution | BLOCKED | BLOCKED | BLOCKED | Display order differs from fitted classes and ADR outcomes lack adjudication
13 | release:medication_ddi_model.joblib | RandomForestClassifier | — / — / — / — / — / — | — | — | No new original attribution | BLOCKED | BLOCKED | BLOCKED | Minor interaction class absent from fitted classes
14 | release:medication_outcome_model.joblib | RandomForestClassifier | — / — / — / — / — / — | — | — | No new original attribution | BLOCKED | BLOCKED | BLOCKED | Class mapping requires adapter and treatment follow-up unavailable
15 | release:pneumonia_model.joblib | HistGradientBoostingClassifier | — / — / — / — / — / — | — | — | No new original attribution | PASS | BLOCKED | BLOCKED | No matched presentation fields and outcome at prediction time
16 | release:pneumonia_public.joblib | LogisticRegression | 0.873 / 0.974 / 0.705 / 0.924 / 0.923 / 0.123 | — | — | No new original attribution | PASS | PASS | BLOCKED | Pediatric benchmark reused. No independently resolved subjects
17 | release:sepsis_model.joblib | HistGradientBoostingClassifier | — / — / — / — / — / — | — | — | No new original attribution | PASS | BLOCKED | BLOCKED | Release endpoint lacks onset timing and compatible longitudinal fields
18 | release:stroke_model.joblib | HistGradientBoostingClassifier | — / — / — / — / — / — | — | — | No new original attribution | PASS | BLOCKED | BLOCKED | Prospective index and incident stroke unavailable
19 | release:tabular_model_hgb.joblib | HistGradientBoostingClassifier | 0.902 / 0.929 / 0.879 / 0.963 / 0.963 / 0.077 | — | — | No new original attribution | PASS | FAIL | FAIL | Legacy preprocessing contamination unresolved for the original
20 | research-v15:sepsis | median, missing flags, standardization, logistic | 0.816 / 0.429 / 0.819 / 0.719 / 0.014 / 0.005 | — | — | No new original attribution | PASS | FAIL | FAIL | Historical false alerts and missed positive stays
21 | research-v15:stroke | median, missing flags, standardization, logistic | 0.624 / 0.783 / 0.617 / 0.751 / 0.098 / 0.039 | — | — | No new original attribution | PASS | FAIL | FAIL | Many false alarms at the shipped low cutoff
22 | research:phase22-ckd-extratrees | Pipeline | 0.970 / 0.952 / 1.000 / 1.000 / 1.000 / 0.020 | — | — | No new original attribution | PASS | PASS | BLOCKED | Grouped development score lacks external keys
23 | research:phase22-diabetes-529-extratrees | Pipeline | 0.829 / 0.955 / 0.605 / 0.958 / 0.980 / 0.081 | — | — | No new original attribution | PASS | FAIL | FAIL | Repeated symptom profiles require subject reconciliation
24 | research:phase22-ilpd-extratrees | Pipeline | 0.762 / 0.804 / 0.659 / 0.781 / 0.898 / 0.187 | — | — | No new original attribution | PASS | PASS | BLOCKED | ILPD subject separation uncertain
25 | research:phase22-pneumoniamnist-cxr | cxr | 0.835 / 0.966 / 0.645 / 0.915 / 0.904 / 0.130 | — | — | IG and Grad-CAM | PASS | FAIL | FAIL | Border changes expose sensitivity in a separate image comparator
26 | research:phase22-ptbxl-ecg | ecg | 0.708 / 0.583 / 0.833 / 0.781 / 0.783 / 0.227 | — | — | No new original attribution | PASS | FAIL | FAIL | Device shift and noise sensitivity unresolved
27 | research:sepsis_research_v1 | Pipeline | 0.848 / 0.364 / 0.854 / 0.638 / 0.046 / 0.214 | — | — | No new original attribution | PASS | FAIL | FAIL | Hourly false alerts and missing adjudicated onset
28 | research:stroke_status_research_v1 | Pipeline | 0.848 / 0.360 / 0.864 / 0.816 / 0.104 / 0.192 | — | — | No new original attribution | PASS | FAIL | FAIL | Low sensitivity on later prior-status survey

## Eligibility review

Models 2 and 22 need external renal records with stable exclusions against [UCI CKD](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease). Model 5 lacks a comparable unexposed Pima cohort. [NHANES laboratory data](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2003/DataFiles/L10AM_C.htm) alone cannot establish a matching endpoint. Model 8 needs cross-site exclusions and harmonization beyond [UCI heart](https://archive.ics.uci.edu/dataset/45/heart+disease). Model 16 requires pediatric records with verified separation from the [existing image source](https://data.mendeley.com/datasets/rscbjbr9sj/2). Model 24 needs independent subject keys beyond [ILPD](https://archive.ics.uci.edu/dataset/225/ilpd). No new compatible confirmation evidence was established. The VinDr class count remains below the locked threshold. See [dataset register](V5_DATASET_REGISTER.md).

Clinical use remains disabled. Synthetic research demonstration is supported. Durable ingestion requires a trusted encounter resolver. Clinical validation, independent review and authorization are outstanding.

## Five-batch follow-up from 1e28cdb

The latest completion register has 38 completed historical records including two owner exclusions, 93 partial and 19 blocked. Scoped counts are 22 engineering, 14 completed experiments, 38 partial, 58 external data, 10 environment, six human review and two owner exclusions. Two new experiments completed, no blockers resolved. Fifty-two of 67 work items remain open. See [log](V5_COMPLETION_LOG.md).

The 28 original model statuses and metric tuples above continue to apply. New coronary, renal and liver candidates all failed at least one development screen. No independent candidate evaluation. The [model registry](../ai/evaluation/v5/model_registry.json) adds pinned provenance and the [comparison report](V5_MODEL_COMPARISONS.md) gives new candidate metrics.

| Horizon | Adaptive MAE | Same retained persistence | Coverage | Width |
| --- | --- | --- | --- | --- |
| 7 | 1.339 | 1.722 | .874 | 4.993 |
| 30 | 1.521 | 2.846 | .885 | 6.638 |
| 60 | 1.648 | 3.874 | .871 | 7.096 |
| 90 | 1.602 | 3.954 | .875 | 6.853 |
| 180 | 1.742 | 4.960 | .863 | 6.991 |

All horizons miss 90% coverage. Availability .837. [Full interval evidence](V5_FORECAST_ADAPTIVE.md).

Local backend 934 passed, 121 skipped, coverage 71.00%. Authenticated journal controls and server routes are implemented, with synthetic and SQLite tests and distinct PostgreSQL CI verification. Windows Docker cannot be run on this host. Use [installation](V5_INSTALLATION.md) for native demo. Independent clinical validation and broader engineering acceptance remain outstanding.

## Engineering recovery follow-up

The register contains 40 completed historical records (including two owner exclusions), 91 partial and 19 blocked. Two more scoped engineering records closed. The 52 open grouped items still contain broader criteria. The explanation matrix covers all 28 original models and remains explicit about interface limitations. No numerical or independent status changes.

The journal is discoverable and supports revision-bound replay. Strict input checks and lazy model loading were verified. Local backend 947 passed, 121 skipped, 71.32% statement coverage. The broad-field mutation selection added after collection passed 17 tests separately. The native Windows startup check passed. No local Docker engine is installed.

[Engineering evidence](V5_ENGINEERING_COMPLETION.md) · [Explanation inventory](V5_EXPLANATION_COVERAGE.md) · [Test evidence](V5_TEST_RESULTS.md) · [Phase register](V5_MASTER_EXECUTION_TRACKER.md).

All engineering phases have been revisited within the existing checkpoint, but the remaining executable work has not been fully exhausted. Clinical and independent validation remain outside the current engineering scope.

## Local completion follow-up after 67cff04

The checkpoint now contains 42 completed historical records including two owner exclusions, 89 partial and 19 blocked. Scoped classifications are 25 engineering, 15 completed experiments, 34 partial, 58 external data, 10 environment, six human review and two owner exclusions. Fifty of 67 consolidated items remain open. Engineering evidence is linked per work item. Independent validation and deployment remain outside the current local engineering scope.

All 28 original binary hashes matched and all 28 current synthetic estimator probes matched the previous aggregate exactly. This exercises the underlying estimator interface. The status of the original clinical input contract remains distinct. Historic tuple order is accuracy, sensitivity, specificity, AUROC, average precision and Brier score. No new original medical outcome scoring. Original and candidate results are described in [V5_MODEL_COMPARISONS.md](V5_MODEL_COMPARISONS.md).

ID | Original | Algorithm | Historical tuple | Current synthetic replay | Technical | Numerical | Independent | Current application or research interface | Explanation
--- | --- | --- | --- | --- | --- | --- | --- | --- | ---
1 | release:ckd_model.joblib | HistGradientBoostingClassifier | 0.620 / 0.992 / 0.000 / 0.327 / 0.511 / 0.287 | passed | PASS | FAIL | FAIL | Underlying estimator research only | offline research only
2 | release:ckd_public.joblib | Pipeline | 0.990 / 0.984 / 1.000 / 1.000 / 1.000 / 0.009 | passed | PASS | PASS | BLOCKED | CKD public | /explain
3 | release:cxr_model_chexpert.pt | chest X-ray | 0.572 / 0.429 / 0.571 / 0.476 / 0.203 / 0.270 | passed | PASS | FAIL | FAIL | Underlying estimator research only | offline research only
4 | release:diabetes_model.joblib | HistGradientBoostingClassifier | 0.349 / 1.000 / 0.000 / 0.536 / 0.337 / 0.549 | passed | PASS | FAIL | FAIL | Underlying estimator research only | offline research only
5 | release:diabetes_public.joblib | Pipeline | 0.719 / 0.776 / 0.688 / 0.824 / 0.696 / 0.170 | passed | PASS | PASS | BLOCKED | Diabetes public | /explain
6 | release:ecg_model_ptbxl.pt | ECG | 0.829 / 0.553 / 0.883 / 0.850 / 0.675 / 0.122 | passed | PASS | BLOCKED | BLOCKED | ECG diagnosis withheld | offline research only
7 | release:fusion_model_gbdt.joblib | HistGradientBoostingClassifier | — / — / — / — / — / — | passed | PASS | BLOCKED | BLOCKED | Fusion withheld | offline research only
8 | release:heart_disease_benchmark.joblib | Pipeline | 0.802 / 0.762 / 0.824 / 0.835 / 0.712 / 0.153 | passed | PASS | PASS | BLOCKED | Heart public | /explain
9 | release:heart_disease_model.joblib | HistGradientBoostingClassifier | 0.934 / 0.929 / 0.939 / 0.992 / 0.991 / 0.036 | passed | PASS | FAIL | FAIL | Underlying estimator research only | offline research only
10 | release:liver_disease_model.joblib | HistGradientBoostingClassifier | 0.286 / 0.000 / 1.000 / 0.612 / 0.772 / 0.367 | passed | PASS | FAIL | FAIL | Underlying estimator research only | offline research only
11 | release:liver_disease_public.joblib | Pipeline | 0.671 / 0.578 / 0.902 / 0.752 / 0.907 / 0.173 | passed | PASS | FAIL | FAIL | Liver public | /explain
12 | release:medication_adr_model.joblib | RandomForestClassifier | — / — / — / — / — / — | passed | BLOCKED | BLOCKED | BLOCKED | Medication combined score withheld | offline research only
13 | release:medication_ddi_model.joblib | RandomForestClassifier | — / — / — / — / — / — | passed | BLOCKED | BLOCKED | BLOCKED | Medication combined score withheld | offline research only
14 | release:medication_outcome_model.joblib | RandomForestClassifier | — / — / — / — / — / — | passed | BLOCKED | BLOCKED | BLOCKED | Medication combined score withheld | offline research only
15 | release:pneumonia_model.joblib | HistGradientBoostingClassifier | — / — / — / — / — / — | passed | PASS | BLOCKED | BLOCKED | Underlying estimator research only | offline research only
16 | release:pneumonia_public.joblib | LogisticRegression | 0.873 / 0.974 / 0.705 / 0.924 / 0.923 / 0.123 | passed | PASS | PASS | BLOCKED | Pneumonia benchmark | /explain
17 | release:sepsis_model.joblib | HistGradientBoostingClassifier | — / — / — / — / — / — | passed | PASS | BLOCKED | BLOCKED | Sepsis synthetic | offline research only
18 | release:stroke_model.joblib | HistGradientBoostingClassifier | — / — / — / — / — / — | passed | PASS | BLOCKED | BLOCKED | Stroke synthetic | offline research only
19 | release:tabular_model_hgb.joblib | HistGradientBoostingClassifier | 0.902 / 0.929 / 0.879 / 0.963 / 0.963 / 0.077 | passed | PASS | FAIL | FAIL | Underlying estimator research only | offline research only
20 | research-v15:sepsis | median, missing flags, standardization, logistic | 0.816 / 0.429 / 0.819 / 0.719 / 0.014 / 0.005 | passed | PASS | FAIL | FAIL | Underlying estimator research only | offline research only
21 | research-v15:stroke | median, missing flags, standardization, logistic | 0.624 / 0.783 / 0.617 / 0.751 / 0.098 / 0.039 | passed | PASS | FAIL | FAIL | Underlying estimator research only | offline research only
22 | research:phase22-ckd-extratrees | Pipeline | 0.970 / 0.952 / 1.000 / 1.000 / 1.000 / 0.020 | passed | PASS | PASS | BLOCKED | Underlying estimator research only | offline research only
23 | research:phase22-diabetes-529-extratrees | Pipeline | 0.829 / 0.955 / 0.605 / 0.958 / 0.980 / 0.081 | passed | PASS | FAIL | FAIL | Underlying estimator research only | offline research only
24 | research:phase22-ilpd-extratrees | Pipeline | 0.762 / 0.804 / 0.659 / 0.781 / 0.898 / 0.187 | passed | PASS | PASS | BLOCKED | Underlying estimator research only | offline research only
25 | research:phase22-pneumoniamnist-cxr | cxr | 0.835 / 0.966 / 0.645 / 0.915 / 0.904 / 0.130 | passed | PASS | FAIL | FAIL | Underlying estimator research only | offline research only
26 | research:phase22-ptbxl-ecg | ecg | 0.708 / 0.583 / 0.833 / 0.781 / 0.783 / 0.227 | passed | PASS | FAIL | FAIL | Underlying estimator research only | offline research only
27 | research:sepsis_research_v1 | Pipeline | 0.848 / 0.364 / 0.854 / 0.638 / 0.046 / 0.214 | passed | PASS | FAIL | FAIL | Underlying estimator research only | offline research only
28 | research:stroke_status_research_v1 | Pipeline | 0.848 / 0.360 / 0.864 / 0.816 / 0.104 / 0.192 | passed | PASS | FAIL | FAIL | Underlying estimator research only | offline research only

Local backend 960 passed, 121 skipped, statement coverage 71.40%. Native synthetic build and startup passed. The latest per-file report includes the local skips. Broader engineering work remains. The checkpoint preserves exact original criteria and the executable next actions. [Test evidence](V5_TEST_RESULTS.md) · [Execution log](V5_COMPLETION_LOG.md) · [Remaining requirements](V5_REMAINING_EXTERNAL_REQUIREMENTS.md).

## Remaining-priority recovery assessment

Original model inventory and scientific decisions remain unchanged: 0 independent PASS, 14 FAIL and 14 BLOCKED under the retained criteria. The seven supported demonstration adapters now provide vectorized bounded batch inference and reference-based explanations; the other original checkpoints remain offline or withheld. Historical benchmark performance is retained. Legacy ECG, release medical imaging and fusion prediction endpoints explicitly withhold diagnosis even with optional dependencies installed. The encounter evidence inventory reports patient-linked and time-scoped journal laboratory/vital evidence and missing modalities. No fusion inference is authorized.

| Scope | Closed | Total |
| --- | ---: | ---: |
| Consolidated work | 20 | 67 |
| Local engineering | 10 | 23 |
| Development research | 9 | 11 |
| Environment | 0 | 3 |
| External and human review | 0 | 29 |
| Owner exclusion | 1 | 1 |

Local backend ran 972 passed and 121 skipped (7393/10293 statements, 71.83%). The local engineering and digital twin objectives remain partial. No model promotion or clinical authorization. See the updated machine-readable register for remaining executable work.

Strict closure added committed journal and configuration fingerprints, PostgreSQL update immutability, offline modality representations, stored artifact identity and faster verified inference. Journal evidence and archived candidate replays have synthetic technical scope. The two portable-path phase records are closed. Ten grouped engineering items, one forecast acceptance item, three environment items and 29 external or human-review items remain open.
