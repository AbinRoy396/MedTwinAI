# v1.6.7 original model reassessment

Old is the archived v1.6.6 decision. Every listed score is newly computed. See [criteria and commands](V167_AUDIT.md), [full metrics](../ai/evaluation/v167/fresh_evaluation_results.json), [heart sites](../ai/evaluation/v167/external_validation.json) and [survey](../ai/evaluation/v167/prior_stroke.json). Excludes leaked Cleveland tests and the five-output ECG probe. Counts are observations. CXR accuracy is macro label accuracy.

|#|Original|SHA-256|Dataset / n / accuracy|Old|Decision|Reason|
|---|---|---|---|---|---|---|
|1|release:ckd_model.joblib|191f54e1b754282035c3286d3453ebf9f4139ac6a3790f5584941a6f676e3a64|https://archive.ics.uci.edu/static/public/336/data.csv / 400 / 62.00%|FAIL|FAIL|auroc, no PR lift, specificity|
|2|release:ckd_public.joblib|52a10f1174ae71be55fcc886a99b23976a14fc7f19de62a9c49aad57cda47b1d|https://archive.ics.uci.edu/static/public/336/data.csv / 100 / 99.00%|PASS|BLOCKED|Verify patient IDs and deduplicate|
|3|release:cxr_model_chexpert.pt|55e4e4bb6c8a63e30301f2a6fe175e97ce37cca0d813f8cf2a231f6c0ebcf1ef|CheXpert v1.0 / 234 / 57.20%|FAIL|FAIL|auroc, no PR lift, sensitivity, specificity|
|4|release:diabetes_model.joblib|1559a7497248cac58785938cc6aeee7985158187c64c04b3daf501c6cc64a9ac|https://openml.org/data/v1/download/37/diabetes.arff / 768 / 34.90%|FAIL|FAIL|auroc, no PR lift, specificity|
|5|release:diabetes_public.joblib|b72caa8b0d95457018660d960ea22732eb941d090e6897ac194c9e85eb6d48c4|https://openml.org/data/v1/download/37/diabetes.arff / 192 / 71.88%|PASS|BLOCKED|Verify patient IDs and deduplicate|
|6|release:ecg_model_ptbxl.pt|3ecaca395849c4467f098fcec2c8d85785175068f4d05197474b94f8b7a9517e|Unavailable|BLOCKED|BLOCKED|PTB-XL training IDs and exact preprocessing run absent. The five-class fold 10 probe may overlap training. Recover a verified exclusion manifest or use an external cohort with the same SCP labels.|
|7|release:fusion_model_gbdt.joblib|ceec7cc29317c1eb7a39780f9b8428c7aafafe1426f6a0ad85af553c8616143d|Unavailable|BLOCKED|BLOCKED|train_multimodal truncates unrelated sources by position. No verified same-person, same-time ECG, CXR and tabular keys. Rebuild with linked modalities and locked subjects.|
|8|release:heart_disease_benchmark.joblib|afe78eea95333794b9b278a63020839b1ab09478838fffe0b190cb645aaa5006|https://archive.ics.uci.edu/ml/machine-learning-databases/heart-disease/processed.hungarian.data / 293 / 80.20%|PASS|BLOCKED|Verify patient IDs and deduplicate|
|9|release:heart_disease_model.joblib|0662f93dc3a4eba1e2fceab5269ecad6ac1abadb90d6a10d94f9cf3bffd1af8a|UCI45 switzerland / 123 / 63.41%<br>UCI45 va / 198 / 65.66%|FAIL|FAIL|auroc, sensitivity, specificity|
|10|release:liver_disease_model.joblib|03e8315d7bcf9e2813286ea67128f291fad9dafb3389260de451fc5b70d71972|https://archive.ics.uci.edu/static/public/225/data.csv / 583 / 28.64%|FAIL|FAIL|auroc, sensitivity|
|11|release:liver_disease_public.joblib|57dcad52713688f7fcd8eb811a4a14aeb43a70a5fad1a87b6854aa9346d7f801|https://archive.ics.uci.edu/static/public/225/data.csv / 143 / 67.13%|PASS|FAIL|sensitivity|
|12|release:medication_adr_model.joblib|c389a7418e6d87ebc9d100684db0471837c28db9eac9c88c05830fae44b00576|Unavailable|BLOCKED|BLOCKED|Synthetic ADR severity. Spontaneous reports lack adjudicated severity and matched non-events with this history. Obtain graded exposure outcomes.|
|13|release:medication_ddi_model.joblib|ec2b685f4a1288cf24d1cf0b2f4478b5e7fde438c0f0e53b87c187df66806331|Unavailable|BLOCKED|BLOCKED|Synthetic four-level DDI graph risk. Rule labels are circular. Obtain adjudicated co-exposures, severity and contraindications for serious miss counts.|
|14|release:medication_outcome_model.joblib|c0d9123b63ec40a40535a546bdc0ae5a4f512e9d1b916ec40e1cac470f4eb615|Unavailable|BLOCKED|BLOCKED|Synthetic response categories without follow-up definition. Obtain linked treatment changes and timed adjudicated outcomes.|
|15|release:pneumonia_model.joblib|a6548f06043b4b2d3be36d6e868657f690d8ee537f2195ab7a0ad562d17e9fa7|Unavailable|BLOCKED|BLOCKED|Synthetic symptoms and labs. PneumoniaMNIST and CheXpert lack the ten tabular inputs. Obtain paired presentation data and adjudication.|
|16|release:pneumonia_public.joblib|4236c5fc612e0e292e68a16a2daa66b7806a8dfec43cd1c42b08c043b6de3249|PneumoniaMNIST 28 / 624 / 87.34%|PASS|BLOCKED|Verify patient IDs and deduplicate|
|17|release:sepsis_model.joblib|fdf4648051ee0f44dc318ca422bbc96a659d6f5f423489e7d56ac6b2782cec2a|Unavailable|BLOCKED|BLOCKED|Synthetic static label without onset, window or horizon. PhysioNet lacks required history fields. Define a timed endpoint and retrain on grouped stays.|
|18|release:stroke_model.joblib|23f1bd1ec4a8073c1adc89968a5523c74b43058cbe8947a48e49e814d4c7cd3a|Unavailable|BLOCKED|BLOCKED|Synthetic score without dated incident or historical status endpoint. NHANES prior stroke lacks matching predictors and timing. Define outcome and retrain.|
|19|release:tabular_model_hgb.joblib|9440d41ae089514b249126e72dd501c73d97604aa2962b97bfa23d7ec1888b53|UCI45 switzerland / 123 / 58.54%<br>UCI45 va / 198 / 57.07%|FAIL|FAIL|auroc, sensitivity, specificity|
|20|research-v15:sepsis|269edbfdd5b34e9bcdd7ce8426192c8af31d3f5bf8eaec10f7b840b92604101d|PhysioNet 2019 B / 1313 / 81.65%|PASS|FAIL|auroc, sensitivity, specificity|
|21|research-v15:stroke|4d3cefc823ac72f48c0d480cb8ee97ada5edcc58bfbd8995b530e2dba0e60c68|NHANES 2015-16 / 1109 / 62.40%<br>NHANES 2009-10 / 6053 / 64.07%|PASS|FAIL|specificity|
|22|research:phase22-ckd-extratrees|a05e4a646262e61a8c10aa28ca03d9ac6b86f44ceb2966fe5a1614351b67d7f5|UCI Chronic Kidney Disease / 100 / 97.00%|PASS|BLOCKED|Verify patient IDs and deduplicate|
|23|research:phase22-diabetes-529-extratrees|53cf4f1582f9e21161267f0aa0d661d51bd324497af04135427f10939c26d87b|UCI Early Stage Diabetes Risk Prediction / 105 / 82.86%|PASS|FAIL|specificity|
|24|research:phase22-ilpd-extratrees|a98361b63a409eb85efa7c9be42ec5db66d99c2c2cf67360f054d8b362b7fcbe|UCI Indian Liver Patient Dataset / 143 / 76.22%|PASS|BLOCKED|Verify patient IDs and deduplicate|
|25|research:phase22-pneumoniamnist-cxr|6621f59fcb3c8719ad990bf1d3652e26cb203a78e6897a65f76da658ed82690d|PneumoniaMNIST 28 / 449 / 83.52%|PASS|FAIL|specificity|
|26|research:phase22-ptbxl-ecg|fc6badf8e5720e83c84fe9f4c440e90f87b8e70ede4be4274e375a1a416bb9ef|PTB-XL 1.0.3 / 48 / 70.83%|PASS|FAIL|auroc, sensitivity|
|27|research:sepsis_research_v1|f2864d6444255b7196709e445881b2f2a3893e39e4bdb65b0030c20bfacf151f|PhysioNet 2019 hours <=48 / 12615 / 84.83%|PASS|FAIL|auroc, sensitivity, specificity|
|28|research:stroke_status_research_v1|16c02cb8eabf376e45b0a5e941818dc2cb8ce57273c742ebe30b1125668234cd|NHANES 2017-18 / 785 / 84.84%<br>NHANES 2009-10 / 6053 / 85.02%|PASS|FAIL|sensitivity|
