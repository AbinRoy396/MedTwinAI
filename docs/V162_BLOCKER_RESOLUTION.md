# v1.6.2 Blocker Resolution

PASS 14; FAIL 5; BLOCKED 9 of 28. PASS coverage 50.0%; 19/28 were evaluated. 4 new external evaluations include 4 performance FAILs.

Compatible external benchmarks were run on the exact persisted artifacts without fitting or threshold selection. The disease release classifiers failed at the saved 0.5 threshold: CKD and diabetes predict every case positive, while liver predicts every case negative. The CXR model was evaluated separately on the locally staged patient-disjoint official CheXpert validation subset.

## Newly evaluated artifacts

| Model | Artifact SHA-256 | Dataset / route | N / positive | Accuracy | Sens. | Prec. | F1 | AUROC | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| release:ckd_model.joblib | `191f54e1b754282035c3286d3453ebf9f4139ac6a3790f5584941a6f676e3a64` | https://archive.ics.uci.edu/static/public/336/data.csv / NEW INDEPENDENT EVALUATION | 400 / 250 | 0.62 | 0.992 | 0.6231155778894473 | 0.7654320987654321 | 0.32697333333333334 | FAIL |
| release:cxr_model_chexpert.pt | `55e4e4bb6c8a63e30301f2a6fe175e97ce37cca0d813f8cf2a231f6c0ebcf1ef` | CheXpert official validation subset with radiologist majority labels; Stanford AIMI / Stanford ML Group / NEW INDEPENDENT EVALUATION | 234 / Atelectasis:80; Cardiomegaly:68; Consolidation:33; Edema:45; Pleural Effusion:67; Pneumonia:8; Pneumothorax:8 | 0.572039072039072 | 0.42857142857142855 | 0.09462759462759462 | 0.14583608097988843 | 0.47595809229468705 | FAIL |
| release:diabetes_model.joblib | `1559a7497248cac58785938cc6aeee7985158187c64c04b3daf501c6cc64a9ac` | https://openml.org/data/v1/download/37/diabetes.arff / NEW INDEPENDENT EVALUATION | 768 / 268 | 0.3489583333333333 | 1.0 | 0.3489583333333333 | 0.5173745173745173 | 0.5355522388059701 | FAIL |
| release:liver_disease_model.joblib | `03e8315d7bcf9e2813286ea67128f291fad9dafb3389260de451fc5b70d71972` | https://archive.ics.uci.edu/static/public/225/data.csv / NEW INDEPENDENT EVALUATION | 583 / 416 | 0.2864493996569468 | 0.0 | 0.0 | 0.0 | 0.6121315062183326 | FAIL |

Patient-cluster bootstrap intervals and confusion matrices are in the JSON evidence file. Remaining blockers:

| Model | Artifact SHA-256 | Dataset / route | N / positive | Accuracy | Sens. | Prec. | F1 | AUROC | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| release:ecg_model_ptbxl.pt | `3ecaca395849c4467f098fcec2c8d85785175068f4d05197474b94f8b7a9517e` | NOT VERIFIED / NO VALID EVALUATION AVAILABLE | NOT VERIFIED / NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | BLOCKED |
| release:fusion_model_gbdt.joblib | `ceec7cc29317c1eb7a39780f9b8428c7aafafe1426f6a0ad85af553c8616143d` | NOT VERIFIED / NO VALID EVALUATION AVAILABLE | NOT VERIFIED / NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | BLOCKED |
| release:medication_adr_model.joblib | `c389a7418e6d87ebc9d100684db0471837c28db9eac9c88c05830fae44b00576` | NOT VERIFIED / NO VALID EVALUATION AVAILABLE | NOT VERIFIED / NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | BLOCKED |
| release:medication_ddi_model.joblib | `ec2b685f4a1288cf24d1cf0b2f4478b5e7fde438c0f0e53b87c187df66806331` | NOT VERIFIED / NO VALID EVALUATION AVAILABLE | NOT VERIFIED / NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | BLOCKED |
| release:medication_outcome_model.joblib | `c0d9123b63ec40a40535a546bdc0ae5a4f512e9d1b916ec40e1cac470f4eb615` | NOT VERIFIED / NO VALID EVALUATION AVAILABLE | NOT VERIFIED / NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | BLOCKED |
| release:pneumonia_model.joblib | `a6548f06043b4b2d3be36d6e868657f690d8ee537f2195ab7a0ad562d17e9fa7` | NOT VERIFIED / NO VALID EVALUATION AVAILABLE | NOT VERIFIED / NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | BLOCKED |
| release:sepsis_model.joblib | `fdf4648051ee0f44dc318ca422bbc96a659d6f5f423489e7d56ac6b2782cec2a` | NOT VERIFIED / NO VALID EVALUATION AVAILABLE | NOT VERIFIED / NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | BLOCKED |
| release:stroke_model.joblib | `23f1bd1ec4a8073c1adc89968a5523c74b43058cbe8947a48e49e814d4c7cd3a` | NOT VERIFIED / NO VALID EVALUATION AVAILABLE | NOT VERIFIED / NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | BLOCKED |
| release:tabular_model_hgb.joblib | `9440d41ae089514b249126e72dd501c73d97604aa2962b97bfa23d7ec1888b53` | NOT VERIFIED / NO VALID EVALUATION AVAILABLE | NOT VERIFIED / NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | NOT VERIFIED | BLOCKED |

## Exact next evidence

- ECG: exact checkpoint preprocessing and patient-level split/IDs, or a compatible labeled ECG cohort disjoint from PTB-XL, with defensible mapping to the five superclasses.
- Fusion: training task/labels, preprocessing, subject-aligned multimodal input and a locked independent subject holdout.
- Heart: recover optional concatenated training CSV and exact matrix order/split; otherwise use a new cohort proven distinct from all training source rows.
- Medication ADR/DDI/outcome: governed independent adjudicated labeled cohort matching each model target, including serious interaction/contraindication references and outcomes.
- Pneumonia: same tabular predictors and clinically adjudicated labels; image datasets are incompatible.
- Sepsis: temporally aligned ICU cohort, exact horizon and patient/hospital split; existing research checkpoint task is not a substitute.
- Stroke: future incident-stroke outcome with temporally prior predictors if intended as risk; current release label generator does not establish an outcome definition.
- Tabular HGB: recover target, dataset, input order, preprocessing and split.
