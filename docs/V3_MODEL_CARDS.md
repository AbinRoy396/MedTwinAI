# Original research model cards

Research only. No clinical use. Historical scores and confidence intervals are in [the benchmark register](V21_MODEL_RESULTS.md). Thresholds describe recorded operating points and never confer approval. Candidates are separate.

## 1. release:ckd_model.joblib

Research target **ckd**. Source generated renal. Horizon no prospective horizon verified.

Technical **PASS**, numerical **FAIL**, independent **FAIL**.

Recorded threshold `0.5`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `["SimpleImputer(strategy='median')", 'StandardScaler()']`

SHA-256 `191f54e1b754282035c3286d3453ebf9f4139ac6a3790f5584941a6f676e3a64`

Next evidence requested — External CKD panel.

## 2. release:ckd_public.joblib

Research target **ckd**. Source UCI336. Horizon no prospective horizon verified.

Technical **PASS**, numerical **PASS**, independent **BLOCKED**.

Recorded threshold `0.4699999999999999`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `see fitted pipeline in architecture`

SHA-256 `52a10f1174ae71be55fcc886a99b23976a14fc7f19de62a9c49aad57cda47b1d`

Next evidence requested — Obtain kidney subject keys.

## 3. release:cxr_model_chexpert.pt

Research target **chest X-ray**. Source CheXpert dev stub, training unknown. Horizon no prospective horizon verified.

Technical **PASS**, numerical **FAIL**, independent **FAIL**.

Recorded threshold `0.5`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `RGB resize 224, ImageNet normalization`

SHA-256 `55e4e4bb6c8a63e30301f2a6fe175e97ce37cca0d813f8cf2a231f6c0ebcf1ef`

Next evidence requested — Secure labeled training images.

## 4. release:diabetes_model.joblib

Research target **diabetes**. Source generated diabetes. Horizon no prospective horizon verified.

Technical **PASS**, numerical **FAIL**, independent **FAIL**.

Recorded threshold `0.5`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `["SimpleImputer(strategy='median')", 'StandardScaler()']`

SHA-256 `1559a7497248cac58785938cc6aeee7985158187c64c04b3daf501c6cc64a9ac`

Next evidence requested — Separate Pima panel.

## 5. release:diabetes_public.joblib

Research target **diabetes**. Source OpenML37. Horizon no prospective horizon verified.

Technical **PASS**, numerical **PASS**, independent **BLOCKED**.

Recorded threshold `0.29`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `see fitted pipeline in architecture`

SHA-256 `b72caa8b0d95457018660d960ea22732eb941d090e6897ac194c9e85eb6d48c4`

Next evidence requested — Obtain Pima subject keys.

## 6. release:ecg_model_ptbxl.pt

Research target **five-output ECG**. Source PTB-XL, exclusion list absent. Horizon no prospective horizon verified.

Technical **PASS**, numerical **BLOCKED**, independent **BLOCKED**.

Recorded threshold `0.5`. Operating point verified `False`. Training exclusion proven `False`.

Preprocessing `phase19_ptbxl.decode, 100 Hz 12 leads. Original training transform unverified`

SHA-256 `3ecaca395849c4467f098fcec2c8d85785175068f4d05197474b94f8b7a9517e`

Next evidence requested — Recover five-label training IDs.

## 7. release:fusion_model_gbdt.joblib

Research target **multimodal fusion**. Source positional fusion. Horizon no prospective horizon verified.

Technical **PASS**, numerical **BLOCKED**, independent **BLOCKED**.

Recorded threshold `None`. Operating point verified `False`. Training exclusion proven `False`.

Preprocessing `13 tabular values followed by 256 ECG and 1024 CXR embedding values`

SHA-256 `ceec7cc29317c1eb7a39780f9b8428c7aafafe1426f6a0ad85af553c8616143d`

Next evidence requested — Link same encounter.

## 8. release:heart_disease_benchmark.joblib

Research target **heart disease**. Source UCI45 Cleveland. Horizon no prospective horizon verified.

Technical **PASS**, numerical **PASS**, independent **BLOCKED**.

Recorded threshold `0.4749999999999999`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `see fitted pipeline in architecture`

SHA-256 `afe78eea95333794b9b278a63020839b1ab09478838fffe0b190cb645aaa5006`

Next evidence requested — Link Cleveland and Hungary patients.

## 9. release:heart_disease_model.joblib

Research target **heart disease**. Source Cleveland derivative. Horizon no prospective horizon verified.

Technical **PASS**, numerical **FAIL**, independent **FAIL**.

Recorded threshold `0.5`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `["SimpleImputer(strategy='median')", 'StandardScaler()']`

SHA-256 `0662f93dc3a4eba1e2fceab5269ecad6ac1abadb90d6a10d94f9cf3bffd1af8a`

Next evidence requested — New keyed cardiac site.

## 10. release:liver_disease_model.joblib

Research target **liver disease**. Source generated liver. Horizon no prospective horizon verified.

Technical **PASS**, numerical **FAIL**, independent **FAIL**.

Recorded threshold `0.5`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `["SimpleImputer(strategy='median')", 'StandardScaler()']`

SHA-256 `03e8315d7bcf9e2813286ea67128f291fad9dafb3389260de451fc5b70d71972`

Next evidence requested — Verify ILPD labs and targets.

## 11. release:liver_disease_public.joblib

Research target **liver disease**. Source ILPD. Horizon no prospective horizon verified.

Technical **PASS**, numerical **FAIL**, independent **FAIL**.

Recorded threshold `0.7449999999999999`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `see fitted pipeline in architecture`

SHA-256 `57dcad52713688f7fcd8eb811a4a14aeb43a70a5fad1a87b6854aa9346d7f801`

Next evidence requested — Improve recall on development data.

## 12. release:medication_adr_model.joblib

Research target **medication ADR**. Source synthetic ADR. Horizon no prospective horizon verified.

Technical **BLOCKED**, numerical **BLOCKED**, independent **BLOCKED**.

Recorded threshold `None`. Operating point verified `False`. Training exclusion proven `False`.

Preprocessing `medication_ml engineered numeric feature row`

SHA-256 `c389a7418e6d87ebc9d100684db0471837c28db9eac9c88c05830fae44b00576`

Next evidence requested — Adjudicate exposures and controls.

## 13. release:medication_ddi_model.joblib

Research target **medication DDI**. Source synthetic DDI. Horizon no prospective horizon verified.

Technical **BLOCKED**, numerical **BLOCKED**, independent **BLOCKED**.

Recorded threshold `None`. Operating point verified `False`. Training exclusion proven `False`.

Preprocessing `medication_ml engineered numeric feature row`

SHA-256 `ec2b685f4a1288cf24d1cf0b2f4478b5e7fde438c0f0e53b87c187df66806331`

Next evidence requested — Grade co-exposures.

## 14. release:medication_outcome_model.joblib

Research target **medication outcome**. Source synthetic response. Horizon no prospective horizon verified.

Technical **BLOCKED**, numerical **BLOCKED**, independent **BLOCKED**.

Recorded threshold `None`. Operating point verified `False`. Training exclusion proven `False`.

Preprocessing `medication_ml engineered numeric feature row`

SHA-256 `c0d9123b63ec40a40535a546bdc0ae5a4f512e9d1b916ec40e1cac470f4eb615`

Next evidence requested — Link treatment and follow-up.

## 15. release:pneumonia_model.joblib

Research target **pneumonia**. Source synthetic presentation. Horizon no prospective horizon verified.

Technical **PASS**, numerical **BLOCKED**, independent **BLOCKED**.

Recorded threshold `None`. Operating point verified `False`. Training exclusion proven `False`.

Preprocessing `["SimpleImputer(strategy='median')", 'StandardScaler()']`

SHA-256 `a6548f06043b4b2d3be36d6e868657f690d8ee537f2195ab7a0ad562d17e9fa7`

Next evidence requested — Collect ten presentation fields.

## 16. release:pneumonia_public.joblib

Research target **pneumonia**. Source PneumoniaMNIST. Horizon no prospective horizon verified.

Technical **PASS**, numerical **PASS**, independent **BLOCKED**.

Recorded threshold `0.73`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `28x28 grayscale, row-major flatten /255`

SHA-256 `4236c5fc612e0e292e68a16a2daa66b7806a8dfec43cd1c42b08c043b6de3249`

Next evidence requested — Recover image subject keys.

## 17. release:sepsis_model.joblib

Research target **sepsis**. Source synthetic sepsis. Horizon unknown.

Technical **PASS**, numerical **BLOCKED**, independent **BLOCKED**.

Recorded threshold `None`. Operating point verified `False`. Training exclusion proven `False`.

Preprocessing `["SimpleImputer(strategy='median')", 'StandardScaler()']`

SHA-256 `fdf4648051ee0f44dc318ca422bbc96a659d6f5f423489e7d56ac6b2782cec2a`

Next evidence requested — Adjudicate onset and risk sets.

## 18. release:stroke_model.joblib

Research target **stroke**. Source synthetic stroke. Horizon unknown.

Technical **PASS**, numerical **BLOCKED**, independent **BLOCKED**.

Recorded threshold `None`. Operating point verified `False`. Training exclusion proven `False`.

Preprocessing `["SimpleImputer(strategy='median')", 'StandardScaler()']`

SHA-256 `23f1bd1ec4a8073c1adc89968a5523c74b43058cbe8947a48e49e814d4c7cd3a`

Next evidence requested — Follow stroke-free cohort.

## 19. release:tabular_model_hgb.joblib

Research target **Cleveland heart classification**. Source Cleveland derivative. Horizon no prospective horizon verified.

Technical **PASS**, numerical **FAIL**, independent **FAIL**.

Recorded threshold `0.5`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `["SimpleImputer(strategy='median')", 'StandardScaler()']`

SHA-256 `9440d41ae089514b249126e72dd501c73d97604aa2962b97bfa23d7ec1888b53`

Next evidence requested — Refit without full-data imputation.

## 20. research-v15:sepsis

Research target **sepsis next-12-hour event classification**. Source PhysioNet 2019. Horizon next 12 hours.

Technical **PASS**, numerical **FAIL**, independent **FAIL**.

Recorded threshold `0.015`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `see fitted pipeline in architecture`

SHA-256 `269edbfdd5b34e9bcdd7ce8426192c8af31d3f5bf8eaec10f7b840b92604101d`

Next evidence requested — Reduce missed events and alarms.

## 21. research-v15:stroke

Research target **cross-sectional historical stroke status**. Source NHANES 2015-16. Horizon prior status.

Technical **PASS**, numerical **FAIL**, independent **FAIL**.

Recorded threshold `0.03`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `see fitted pipeline in architecture`

SHA-256 `4d3cefc823ac72f48c0d480cb8ee97ada5edcc58bfbd8995b530e2dba0e60c68`

Next evidence requested — Reduce historical false positives.

## 22. research:phase22-ckd-extratrees

Research target **ckd**. Source UCI336. Horizon no prospective horizon verified.

Technical **PASS**, numerical **PASS**, independent **BLOCKED**.

Recorded threshold `0.42999999999999994`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `see fitted pipeline in architecture`

SHA-256 `a05e4a646262e61a8c10aa28ca03d9ac6b86f44ceb2966fe5a1614351b67d7f5`

Next evidence requested — Obtain kidney subject keys.

## 23. research:phase22-diabetes-529-extratrees

Research target **diabetes_529**. Source UCI529. Horizon no prospective horizon verified.

Technical **PASS**, numerical **FAIL**, independent **FAIL**.

Recorded threshold `0.14999999999999997`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `see fitted pipeline in architecture`

SHA-256 `53cf4f1582f9e21161267f0aa0d661d51bd324497af04135427f10939c26d87b`

Next evidence requested — Verify repeated profiles.

## 24. research:phase22-ilpd-extratrees

Research target **liver**. Source ILPD. Horizon no prospective horizon verified.

Technical **PASS**, numerical **PASS**, independent **BLOCKED**.

Recorded threshold `0.4499999999999999`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `see fitted pipeline in architecture`

SHA-256 `a98361b63a409eb85efa7c9be42ec5db66d99c2c2cf67360f054d8b362b7fcbe`

Next evidence requested — Obtain ILPD keys.

## 25. research:phase22-pneumoniamnist-cxr

Research target **pneumonia image**. Source PneumoniaMNIST. Horizon no prospective horizon verified.

Technical **PASS**, numerical **FAIL**, independent **FAIL**.

Recorded threshold `0.5`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `28x28 grayscale /255`

SHA-256 `6621f59fcb3c8719ad990bf1d3652e26cb203a78e6897a65f76da658ed82690d`

Next evidence requested — Independent radiograph panel.

## 26. research:phase22-ptbxl-ecg

Research target **binary ECG abnormality**. Source PTB-XL. Horizon no prospective horizon verified.

Technical **PASS**, numerical **FAIL**, independent **FAIL**.

Recorded threshold `0.5`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `phase19_ptbxl.decode, 100 Hz 12 leads. Original training transform unverified`

SHA-256 `fc6badf8e5720e83c84fe9f4c440e90f87b8e70ede4be4274e375a1a416bb9ef`

Next evidence requested — Validate noise and misses.

## 27. research:sepsis_research_v1

Research target **hourly_sepsis_label_classification**. Source PhysioNet 2019. Horizon hourly challenge label.

Technical **PASS**, numerical **FAIL**, independent **FAIL**.

Recorded threshold `0.6099507782063838`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `see fitted pipeline in architecture`

SHA-256 `f2864d6444255b7196709e445881b2f2a3893e39e4bdb65b0030c20bfacf151f`

Next evidence requested — Reduce hourly false alarms.

## 28. research:stroke_status_research_v1

Research target **prior_stroke_status_classification**. Source NHANES 2017-18. Horizon prior status.

Technical **PASS**, numerical **FAIL**, independent **FAIL**.

Recorded threshold `0.6898679783160517`. Operating point verified `True`. Training exclusion proven `False`.

Preprocessing `see fitted pipeline in architecture`

SHA-256 `16c02cb8eabf376e45b0a5e941818dc2cb8ce57273c742ebe30b1125668234cd`

Next evidence requested — Reduce missed historical cases.
