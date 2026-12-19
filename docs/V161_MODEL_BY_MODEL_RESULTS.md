# v1.6.1 model-by-model results

The complete 28-instance table, exact hashes, metrics, independent statuses, and per-model blockers/actions are in [the machine-readable inventory](../ai/evaluation/v161_all_model_results.csv) and [JSON evidence](../ai/evaluation/v161_all_model_results.json). No missing metric is imputed.

- `release:ckd_model.joblib`: **BLOCKED** — Synthetic-demo HGB checkpoint; embedded metrics only. No original held-out rows, labels, split manifest, or independent prediction vector. Releasing the synthetic training cohort would still not establish an independent holdout.
- `release:ckd_public.joblib`: **PASS** — Fresh inference replay on checksum-verified held-out public data.
- `release:cxr_model_chexpert.pt`: **BLOCKED** — Strict checkpoint load succeeds, but CheXpert image files and patient-level held-out manifest are not present locally. The available PneumoniaMNIST research checkpoint is a different artifact and cannot substitute.
- `release:diabetes_model.joblib`: **BLOCKED** — Synthetic-demo HGB checkpoint; no original held-out cohort, labels, or split manifest. Public Pima is a different population and does not match this saved feature schema/provenance.
- `release:diabetes_public.joblib`: **PASS** — Fresh inference replay on checksum-verified held-out public data.
- `release:ecg_model_ptbxl.pt`: **BLOCKED** — Checkpoint loads strictly; the matching original PTB-XL held-out record IDs and split manifest for this release checkpoint are absent. Phase 22 ECG is a distinct checkpoint and split.
- `release:fusion_model_gbdt.joblib`: **BLOCKED** — Artifact has tabular/ECG/CXR feature dimensions but no aligned original multimodal holdout, labels, or fusion preprocessing/split manifest.
- `release:heart_disease_benchmark.joblib`: **PASS** — Fresh inference replay on checksum-verified held-out public data.
- `release:heart_disease_model.joblib`: **BLOCKED** — Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. Public heart benchmark validates a different artifact only.
- `release:liver_disease_model.joblib`: **BLOCKED** — Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. Public ILPD replay validates the separate public classifier only.
- `release:liver_disease_public.joblib`: **PASS** — Fresh inference replay on checksum-verified held-out public data.
- `release:medication_adr_model.joblib`: **BLOCKED** — Original training source is seeded synthetic cohort generation in ai/medication/medication_ml.py; no independent labeled ADR cases or held-out records. Requires governed, independently adjudicated medication cohort.
- `release:medication_ddi_model.joblib`: **BLOCKED** — Original training source is seeded synthetic cohort generation; no independent labeled DDI cases, serious-interaction standard, or held-out records. Requires independently adjudicated interaction cohort.
- `release:medication_outcome_model.joblib`: **BLOCKED** — Original training source is seeded synthetic cohort generation; no independent treatment outcome cohort or held-out records. Requires governed longitudinal treatment/outcome labels.
- `release:pneumonia_model.joblib`: **BLOCKED** — Synthetic-demo tabular checkpoint; no original held-out rows/labels/split. PneumoniaMNIST is image data and a distinct public artifact, so cannot validate this model.
- `release:pneumonia_public.joblib`: **PASS** — Fresh inference replay on checksum-verified held-out public data.
- `release:sepsis_model.joblib`: **BLOCKED** — Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. v1.5/Phase 25 sepsis models are distinct saved artifacts and tasks.
- `release:stroke_model.joblib`: **BLOCKED** — Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. v1.5 NHANES model is a distinct artifact/task and cannot substitute.
- `release:tabular_model_hgb.joblib`: **BLOCKED** — HGB artifact has a feature schema but no task identity, original labels, held-out inputs, split manifest, or associated prediction vector. Public heart/tabular benchmarks are distinct artifacts.
- `research-v15:sepsis`: **PASS** — Fresh inference replay independently verified by scripts/v15_verify.py; predictive limitations remain.
- `research-v15:stroke`: **PASS** — Fresh inference replay independently verified by scripts/v15_verify.py; predictive limitations remain.
- `research:phase22-ckd-extratrees`: **PASS** — Fresh inference replay matched the recorded held-out score vector and independent metrics.
- `research:phase22-diabetes-529-extratrees`: **PASS** — Fresh inference replay matched the recorded held-out score vector and independent metrics.
- `research:phase22-ilpd-extratrees`: **PASS** — Fresh inference replay matched the recorded held-out score vector and independent metrics.
- `research:phase22-pneumoniamnist-cxr`: **PASS** — Fresh inference replay matched the recorded held-out score vector and independent metrics.
- `research:phase22-ptbxl-ecg`: **PASS** — Fresh inference replay matched the recorded held-out score vector and independent metrics.
- `research:sepsis_research_v1`: **PASS** — Fresh inference replay matched the recorded held-out score vector and independent metrics.
- `research:stroke_status_research_v1`: **PASS** — Fresh inference replay matched the recorded held-out score vector and independent metrics.