# V2.4 original artifact register

V2.4 hashes rechecked against the original inventory. Historical [datasets, counts, metrics and intervals](V21_MODEL_RESULTS.md) carried forward. No new labeled confirmation.

ID | Artifact | Technical | Numerical | Independent | Next requirement | SHA256
---|---|---|---|---|---|---
1 | release:ckd_model.joblib | PASS | FAIL | FAIL | External CKD panel | 191f54e1b754282035c3286d3453ebf9f4139ac6a3790f5584941a6f676e3a64
2 | release:ckd_public.joblib | PASS | PASS | BLOCKED | Obtain kidney subject keys | 52a10f1174ae71be55fcc886a99b23976a14fc7f19de62a9c49aad57cda47b1d
3 | release:cxr_model_chexpert.pt | PASS | FAIL | FAIL | Secure labeled training images | 55e4e4bb6c8a63e30301f2a6fe175e97ce37cca0d813f8cf2a231f6c0ebcf1ef
4 | release:diabetes_model.joblib | PASS | FAIL | FAIL | Separate Pima panel | 1559a7497248cac58785938cc6aeee7985158187c64c04b3daf501c6cc64a9ac
5 | release:diabetes_public.joblib | PASS | PASS | BLOCKED | Obtain Pima subject keys | b72caa8b0d95457018660d960ea22732eb941d090e6897ac194c9e85eb6d48c4
6 | release:ecg_model_ptbxl.pt | PASS | BLOCKED | BLOCKED | Recover five-label training IDs | 3ecaca395849c4467f098fcec2c8d85785175068f4d05197474b94f8b7a9517e
7 | release:fusion_model_gbdt.joblib | PASS | BLOCKED | BLOCKED | Link same encounter | ceec7cc29317c1eb7a39780f9b8428c7aafafe1426f6a0ad85af553c8616143d
8 | release:heart_disease_benchmark.joblib | PASS | PASS | BLOCKED | Link Cleveland and Hungary patients | afe78eea95333794b9b278a63020839b1ab09478838fffe0b190cb645aaa5006
9 | release:heart_disease_model.joblib | PASS | FAIL | FAIL | New keyed cardiac site | 0662f93dc3a4eba1e2fceab5269ecad6ac1abadb90d6a10d94f9cf3bffd1af8a
10 | release:liver_disease_model.joblib | PASS | FAIL | FAIL | Verify ILPD labs and targets | 03e8315d7bcf9e2813286ea67128f291fad9dafb3389260de451fc5b70d71972
11 | release:liver_disease_public.joblib | PASS | FAIL | FAIL | Improve recall on development data | 57dcad52713688f7fcd8eb811a4a14aeb43a70a5fad1a87b6854aa9346d7f801
12 | release:medication_adr_model.joblib | BLOCKED | BLOCKED | BLOCKED | Adjudicate exposures and controls | c389a7418e6d87ebc9d100684db0471837c28db9eac9c88c05830fae44b00576
13 | release:medication_ddi_model.joblib | BLOCKED | BLOCKED | BLOCKED | Grade co-exposures | ec2b685f4a1288cf24d1cf0b2f4478b5e7fde438c0f0e53b87c187df66806331
14 | release:medication_outcome_model.joblib | BLOCKED | BLOCKED | BLOCKED | Link treatment and follow-up | c0d9123b63ec40a40535a546bdc0ae5a4f512e9d1b916ec40e1cac470f4eb615
15 | release:pneumonia_model.joblib | PASS | BLOCKED | BLOCKED | Collect ten presentation fields | a6548f06043b4b2d3be36d6e868657f690d8ee537f2195ab7a0ad562d17e9fa7
16 | release:pneumonia_public.joblib | PASS | PASS | BLOCKED | Recover image subject keys | 4236c5fc612e0e292e68a16a2daa66b7806a8dfec43cd1c42b08c043b6de3249
17 | release:sepsis_model.joblib | PASS | BLOCKED | BLOCKED | Adjudicate onset and risk sets | fdf4648051ee0f44dc318ca422bbc96a659d6f5f423489e7d56ac6b2782cec2a
18 | release:stroke_model.joblib | PASS | BLOCKED | BLOCKED | Follow stroke-free cohort | 23f1bd1ec4a8073c1adc89968a5523c74b43058cbe8947a48e49e814d4c7cd3a
19 | release:tabular_model_hgb.joblib | PASS | FAIL | FAIL | Refit without full-data imputation | 9440d41ae089514b249126e72dd501c73d97604aa2962b97bfa23d7ec1888b53
20 | research-v15:sepsis | PASS | FAIL | FAIL | Reduce missed events and alarms | 269edbfdd5b34e9bcdd7ce8426192c8af31d3f5bf8eaec10f7b840b92604101d
21 | research-v15:stroke | PASS | FAIL | FAIL | Reduce historical false positives | 4d3cefc823ac72f48c0d480cb8ee97ada5edcc58bfbd8995b530e2dba0e60c68
22 | research:phase22-ckd-extratrees | PASS | PASS | BLOCKED | Obtain kidney subject keys | a05e4a646262e61a8c10aa28ca03d9ac6b86f44ceb2966fe5a1614351b67d7f5
23 | research:phase22-diabetes-529-extratrees | PASS | FAIL | FAIL | Verify repeated profiles | 53cf4f1582f9e21161267f0aa0d661d51bd324497af04135427f10939c26d87b
24 | research:phase22-ilpd-extratrees | PASS | PASS | BLOCKED | Obtain ILPD keys | a98361b63a409eb85efa7c9be42ec5db66d99c2c2cf67360f054d8b362b7fcbe
25 | research:phase22-pneumoniamnist-cxr | PASS | FAIL | FAIL | Independent radiograph panel | 6621f59fcb3c8719ad990bf1d3652e26cb203a78e6897a65f76da658ed82690d
26 | research:phase22-ptbxl-ecg | PASS | FAIL | FAIL | Validate noise and misses | fc6badf8e5720e83c84fe9f4c440e90f87b8e70ede4be4274e375a1a416bb9ef
27 | research:sepsis_research_v1 | PASS | FAIL | FAIL | Reduce hourly false alarms | f2864d6444255b7196709e445881b2f2a3893e39e4bdb65b0030c20bfacf151f
28 | research:stroke_status_research_v1 | PASS | FAIL | FAIL | Reduce missed historical cases | 16c02cb8eabf376e45b0a5e941818dc2cb8ce57273c742ebe30b1125668234cd
