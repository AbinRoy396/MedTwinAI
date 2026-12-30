# v1.6.1 model inventory and evidence status

The inventory preserves the v1.6 denominator and adds model-specific evidence/action notes in `ai/evaluation/v161_all_model_results.json`. PASS means an unchanged saved artifact was replayed on an identified, checksum-verified held-out set. Loading, embedded metrics, synthetic conformance, and another model's replay do not qualify.

| Model | Task | Artifact SHA-256 | Dataset | Test n | Accuracy | Sensitivity | Status |
|---|---|---|---|---:|---:|---:|---|
| `release:ckd_model.joblib` | ckd | `191f54e1b754282035c3286d3453ebf9f4139ac6a3790f5584941a6f676e3a64` | NOT VERIFIED | N/A | N/A | N/A | BLOCKED |
| `release:ckd_public.joblib` | ckd | `52a10f1174ae71be55fcc886a99b23976a14fc7f19de62a9c49aad57cda47b1d` | https://archive.ics.uci.edu/static/public/336/data.csv | 100 | 0.99 | 0.9838709677419355 | PASS |
| `release:cxr_model_chexpert.pt` | chest X-ray | `55e4e4bb6c8a63e30301f2a6fe175e97ce37cca0d813f8cf2a231f6c0ebcf1ef` | NOT VERIFIED | N/A | N/A | N/A | BLOCKED |
| `release:diabetes_model.joblib` | diabetes | `1559a7497248cac58785938cc6aeee7985158187c64c04b3daf501c6cc64a9ac` | NOT VERIFIED | N/A | N/A | N/A | BLOCKED |
| `release:diabetes_public.joblib` | diabetes | `b72caa8b0d95457018660d960ea22732eb941d090e6897ac194c9e85eb6d48c4` | https://openml.org/data/v1/download/37/diabetes.arff | 192 | 0.71875 | 0.7761194029850746 | PASS |
| `release:ecg_model_ptbxl.pt` | ECG | `3ecaca395849c4467f098fcec2c8d85785175068f4d05197474b94f8b7a9517e` | NOT VERIFIED | N/A | N/A | N/A | BLOCKED |
| `release:fusion_model_gbdt.joblib` | multimodal fusion | `ceec7cc29317c1eb7a39780f9b8428c7aafafe1426f6a0ad85af553c8616143d` | NOT VERIFIED | N/A | N/A | N/A | BLOCKED |
| `release:heart_disease_benchmark.joblib` | heart disease | `afe78eea95333794b9b278a63020839b1ab09478838fffe0b190cb645aaa5006` | https://archive.ics.uci.edu/ml/machine-learning-databases/heart-disease/processed.hungarian.data | 293 | 0.8020477815699659 | 0.7619047619047619 | PASS |
| `release:heart_disease_model.joblib` | heart disease | `0662f93dc3a4eba1e2fceab5269ecad6ac1abadb90d6a10d94f9cf3bffd1af8a` | NOT VERIFIED | N/A | N/A | N/A | BLOCKED |
| `release:liver_disease_model.joblib` | liver disease | `03e8315d7bcf9e2813286ea67128f291fad9dafb3389260de451fc5b70d71972` | NOT VERIFIED | N/A | N/A | N/A | BLOCKED |
| `release:liver_disease_public.joblib` | liver disease | `57dcad52713688f7fcd8eb811a4a14aeb43a70a5fad1a87b6854aa9346d7f801` | https://archive.ics.uci.edu/static/public/225/data.csv | 143 | 0.6713286713286714 | 0.5784313725490197 | PASS |
| `release:medication_adr_model.joblib` | medication ADR | `c389a7418e6d87ebc9d100684db0471837c28db9eac9c88c05830fae44b00576` | NOT VERIFIED | N/A | N/A | N/A | BLOCKED |
| `release:medication_ddi_model.joblib` | medication DDI | `ec2b685f4a1288cf24d1cf0b2f4478b5e7fde438c0f0e53b87c187df66806331` | NOT VERIFIED | N/A | N/A | N/A | BLOCKED |
| `release:medication_outcome_model.joblib` | medication outcome | `c0d9123b63ec40a40535a546bdc0ae5a4f512e9d1b916ec40e1cac470f4eb615` | NOT VERIFIED | N/A | N/A | N/A | BLOCKED |
| `release:pneumonia_model.joblib` | pneumonia | `a6548f06043b4b2d3be36d6e868657f690d8ee537f2195ab7a0ad562d17e9fa7` | NOT VERIFIED | N/A | N/A | N/A | BLOCKED |
| `release:pneumonia_public.joblib` | pneumonia | `4236c5fc612e0e292e68a16a2daa66b7806a8dfec43cd1c42b08c043b6de3249` | https://zenodo.org/records/10519652/files/pneumoniamnist.npz?download=1 | 624 | 0.8733974358974359 | 0.9743589743589743 | PASS |
| `release:sepsis_model.joblib` | sepsis | `fdf4648051ee0f44dc318ca422bbc96a659d6f5f423489e7d56ac6b2782cec2a` | NOT VERIFIED | N/A | N/A | N/A | BLOCKED |
| `release:stroke_model.joblib` | stroke | `23f1bd1ec4a8073c1adc89968a5523c74b43058cbe8947a48e49e814d4c7cd3a` | NOT VERIFIED | N/A | N/A | N/A | BLOCKED |
| `release:tabular_model_hgb.joblib` | tabular fusion | `9440d41ae089514b249126e72dd501c73d97604aa2962b97bfa23d7ec1888b53` | NOT VERIFIED | N/A | N/A | N/A | BLOCKED |
| `research-v15:sepsis` | sepsis next-12-hour event classification | `269edbfdd5b34e9bcdd7ce8426192c8af31d3f5bf8eaec10f7b840b92604101d` | PhysioNet/CinC 2019 hospital B | 1313 | 0.8164508758568164 | 0.42857142857142855 | PASS |
| `research-v15:stroke` | cross-sectional historical stroke status | `4d3cefc823ac72f48c0d480cb8ee97ada5edcc58bfbd8995b530e2dba0e60c68` | NHANES 2015-2016 | 1109 | 0.6239855725879171 | 0.782608695652174 | PASS |
| `research:phase22-ckd-extratrees` | ckd | `a05e4a646262e61a8c10aa28ca03d9ac6b86f44ceb2966fe5a1614351b67d7f5` | UCI Chronic Kidney Disease | 100 | 0.97 | 0.9516129032258065 | PASS |
| `research:phase22-diabetes-529-extratrees` | diabetes_529 | `53cf4f1582f9e21161267f0aa0d661d51bd324497af04135427f10939c26d87b` | UCI Early Stage Diabetes Risk Prediction | 105 | 0.8285714285714286 | 0.9552238805970149 | PASS |
| `research:phase22-ilpd-extratrees` | liver | `a98361b63a409eb85efa7c9be42ec5db66d99c2c2cf67360f054d8b362b7fcbe` | UCI Indian Liver Patient Dataset | 143 | 0.7622377622377622 | 0.803921568627451 | PASS |
| `research:phase22-pneumoniamnist-cxr` | cxr | `6621f59fcb3c8719ad990bf1d3652e26cb203a78e6897a65f76da658ed82690d` | NOT VERIFIED | 449 | 0.8351893095768375 | 0.9661654135338346 | PASS |
| `research:phase22-ptbxl-ecg` | ecg | `fc6badf8e5720e83c84fe9f4c440e90f87b8e70ede4be4274e375a1a416bb9ef` | NOT VERIFIED | 48 | 0.7083333333333334 | 0.5833333333333334 | PASS |
| `research:sepsis_research_v1` | hourly_sepsis_label_classification | `f2864d6444255b7196709e445881b2f2a3893e39e4bdb65b0030c20bfacf151f` | PhysioNet/CinC Challenge 2019; public subset; patient-level test split | 12615 | 0.8482758620689655 | 0.36428571428571427 | PASS |
| `research:stroke_status_research_v1` | prior_stroke_status_classification | `16c02cb8eabf376e45b0a5e941818dc2cb8ce57273c742ebe30b1125668234cd` | NHANES 2017-2018; self-reported prior stroke status | 785 | 0.8484076433121019 | 0.36 | PASS |

## Blocked release artifacts

### `release:ckd_model.joblib`

- Artifact: `ai/models/ckd_model.joblib`; SHA-256 `191f54e1b754282035c3286d3453ebf9f4139ac6a3790f5584941a6f676e3a64`; load: `LOAD_OK`.
- Original data source: Synthetic-demo CKD feature generator; independent holdout unavailable.
- Missing evidence: Synthetic-demo HGB checkpoint; embedded metrics only. No original held-out rows, labels, split manifest, or independent prediction vector. Releasing the synthetic training cohort would still not establish an independent holdout.
- Required action: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
- Locally resolvable: **No**. External data/authorization: **Required**.

### `release:cxr_model_chexpert.pt`

- Artifact: `ai/models/cxr_model_chexpert.pt`; SHA-256 `55e4e4bb6c8a63e30301f2a6fe175e97ce37cca0d813f8cf2a231f6c0ebcf1ef`; load: `STRICT_STATE_LOAD_OK`.
- Original data source: CheXpert; authorized images and patient holdout unavailable.
- Missing evidence: Strict checkpoint load succeeds, but CheXpert image files and patient-level held-out manifest are not present locally. The available PneumoniaMNIST research checkpoint is a different artifact and cannot substitute.
- Required action: Obtain authorized CheXpert images plus the original patient-level split IDs and preprocessing manifest; run duplicate screening and replay the exact saved checkpoint.
- Locally resolvable: **No**. External data/authorization: **Required**.

### `release:diabetes_model.joblib`

- Artifact: `ai/models/diabetes_model.joblib`; SHA-256 `1559a7497248cac58785938cc6aeee7985158187c64c04b3daf501c6cc64a9ac`; load: `LOAD_OK`.
- Original data source: Synthetic-demo diabetes feature generator; independent holdout unavailable.
- Missing evidence: Synthetic-demo HGB checkpoint; no original held-out cohort, labels, or split manifest. Public Pima is a different population and does not match this saved feature schema/provenance.
- Required action: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
- Locally resolvable: **No**. External data/authorization: **Required**.

### `release:ecg_model_ptbxl.pt`

- Artifact: `ai/models/ecg_model_ptbxl.pt`; SHA-256 `3ecaca395849c4467f098fcec2c8d85785175068f4d05197474b94f8b7a9517e`; load: `STRICT_STATE_LOAD_OK`.
- Original data source: PTB-XL; exact release split unavailable.
- Missing evidence: Checkpoint loads strictly; the matching original PTB-XL held-out record IDs and split manifest for this release checkpoint are absent. Phase 22 ECG is a distinct checkpoint and split.
- Required action: Recover authorized PTB-XL record IDs, patient-level split manifest, and exact signal preprocessing used for this checkpoint; replay by patient, not record.
- Locally resolvable: **No**. External data/authorization: **Required**.

### `release:fusion_model_gbdt.joblib`

- Artifact: `ai/models/fusion_model_gbdt.joblib`; SHA-256 `ceec7cc29317c1eb7a39780f9b8428c7aafafe1426f6a0ad85af553c8616143d`; load: `LOAD_OK`.
- Original data source: Multimodal fusion source not recorded with checkpoint.
- Missing evidence: Artifact has tabular/ECG/CXR feature dimensions but no aligned original multimodal holdout, labels, or fusion preprocessing/split manifest.
- Required action: Recover aligned held-out multimodal feature vectors, labels, preprocessing version, subject-level split IDs, and output semantics.
- Locally resolvable: **No**. External data/authorization: **Required**.

### `release:heart_disease_model.joblib`

- Artifact: `ai/models/heart_disease_model.joblib`; SHA-256 `0662f93dc3a4eba1e2fceab5269ecad6ac1abadb90d6a10d94f9cf3bffd1af8a`; load: `LOAD_OK`.
- Original data source: Synthetic-demo heart feature generator; independent holdout unavailable.
- Missing evidence: Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. Public heart benchmark validates a different artifact only.
- Required action: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
- Locally resolvable: **No**. External data/authorization: **Required**.

### `release:liver_disease_model.joblib`

- Artifact: `ai/models/liver_disease_model.joblib`; SHA-256 `03e8315d7bcf9e2813286ea67128f291fad9dafb3389260de451fc5b70d71972`; load: `LOAD_OK`.
- Original data source: Synthetic-demo liver feature generator; independent holdout unavailable.
- Missing evidence: Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. Public ILPD replay validates the separate public classifier only.
- Required action: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
- Locally resolvable: **No**. External data/authorization: **Required**.

### `release:medication_adr_model.joblib`

- Artifact: `ai/models/medication_adr_model.joblib`; SHA-256 `c389a7418e6d87ebc9d100684db0471837c28db9eac9c88c05830fae44b00576`; load: `LOAD_OK`.
- Original data source: Seeded synthetic medication cohort generator.
- Missing evidence: Original training source is seeded synthetic cohort generation in ai/medication/medication_ml.py; no independent labeled ADR cases or held-out records. Requires governed, independently adjudicated medication cohort.
- Required action: Supply a governed independent cohort with adjudicated labels/reference standards, patient/group split IDs, provenance and feature mapping; assess false negatives and coverage.
- Locally resolvable: **No**. External data/authorization: **Required**.

### `release:medication_ddi_model.joblib`

- Artifact: `ai/models/medication_ddi_model.joblib`; SHA-256 `ec2b685f4a1288cf24d1cf0b2f4478b5e7fde438c0f0e53b87c187df66806331`; load: `LOAD_OK`.
- Original data source: Seeded synthetic medication cohort generator.
- Missing evidence: Original training source is seeded synthetic cohort generation; no independent labeled DDI cases, serious-interaction standard, or held-out records. Requires independently adjudicated interaction cohort.
- Required action: Supply a governed independent cohort with adjudicated labels/reference standards, patient/group split IDs, provenance and feature mapping; assess false negatives and coverage.
- Locally resolvable: **No**. External data/authorization: **Required**.

### `release:medication_outcome_model.joblib`

- Artifact: `ai/models/medication_outcome_model.joblib`; SHA-256 `c0d9123b63ec40a40535a546bdc0ae5a4f512e9d1b916ec40e1cac470f4eb615`; load: `LOAD_OK`.
- Original data source: Seeded synthetic medication cohort generator.
- Missing evidence: Original training source is seeded synthetic cohort generation; no independent treatment outcome cohort or held-out records. Requires governed longitudinal treatment/outcome labels.
- Required action: Supply a governed independent cohort with adjudicated labels/reference standards, patient/group split IDs, provenance and feature mapping; assess false negatives and coverage.
- Locally resolvable: **No**. External data/authorization: **Required**.

### `release:pneumonia_model.joblib`

- Artifact: `ai/models/pneumonia_model.joblib`; SHA-256 `a6548f06043b4b2d3be36d6e868657f690d8ee537f2195ab7a0ad562d17e9fa7`; load: `LOAD_OK`.
- Original data source: Synthetic-demo tabular pneumonia generator; image benchmarks are not matching data.
- Missing evidence: Synthetic-demo tabular checkpoint; no original held-out rows/labels/split. PneumoniaMNIST is image data and a distinct public artifact, so cannot validate this model.
- Required action: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
- Locally resolvable: **No**. External data/authorization: **Required**.

### `release:sepsis_model.joblib`

- Artifact: `ai/models/sepsis_model.joblib`; SHA-256 `fdf4648051ee0f44dc318ca422bbc96a659d6f5f423489e7d56ac6b2782cec2a`; load: `LOAD_OK`.
- Original data source: Synthetic-demo sepsis feature generator; independent holdout unavailable.
- Missing evidence: Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. v1.5/Phase 25 sepsis models are distinct saved artifacts and tasks.
- Required action: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
- Locally resolvable: **No**. External data/authorization: **Required**.

### `release:stroke_model.joblib`

- Artifact: `ai/models/stroke_model.joblib`; SHA-256 `23f1bd1ec4a8073c1adc89968a5523c74b43058cbe8947a48e49e814d4c7cd3a`; load: `LOAD_OK`.
- Original data source: Synthetic-demo stroke feature generator; independent holdout unavailable.
- Missing evidence: Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. v1.5 NHANES model is a distinct artifact/task and cannot substitute.
- Required action: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
- Locally resolvable: **No**. External data/authorization: **Required**.

### `release:tabular_model_hgb.joblib`

- Artifact: `ai/models/tabular_model_hgb.joblib`; SHA-256 `9440d41ae089514b249126e72dd501c73d97604aa2962b97bfa23d7ec1888b53`; load: `LOAD_OK`.
- Original data source: Original task/dataset/split not identified in artifact metadata.
- Missing evidence: HGB artifact has a feature schema but no task identity, original labels, held-out inputs, split manifest, or associated prediction vector. Public heart/tabular benchmarks are distinct artifacts.
- Required action: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
- Locally resolvable: **No**. External data/authorization: **Required**.
