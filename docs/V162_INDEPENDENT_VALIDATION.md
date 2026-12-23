# v1.6.2 Independent Validation

PASS 14; FAIL 5; BLOCKED 9 of 28. PASS coverage 50.0%; 19/28 were evaluated. 4 new external evaluations include 4 performance FAILs.

New evaluation rows:

| Model | Artifact SHA-256 | Dataset / route | N / positive | Accuracy | Sens. | Prec. | F1 | AUROC | Status |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| release:ckd_model.joblib | `191f54e1b754282035c3286d3453ebf9f4139ac6a3790f5584941a6f676e3a64` | https://archive.ics.uci.edu/static/public/336/data.csv / NEW INDEPENDENT EVALUATION | 400 / 250 | 0.62 | 0.992 | 0.6231155778894473 | 0.7654320987654321 | 0.32697333333333334 | FAIL |
| release:cxr_model_chexpert.pt | `55e4e4bb6c8a63e30301f2a6fe175e97ce37cca0d813f8cf2a231f6c0ebcf1ef` | CheXpert official validation subset with radiologist majority labels; Stanford AIMI / Stanford ML Group / NEW INDEPENDENT EVALUATION | 234 / Atelectasis:80; Cardiomegaly:68; Consolidation:33; Edema:45; Pleural Effusion:67; Pneumonia:8; Pneumothorax:8 | 0.572039072039072 | 0.42857142857142855 | 0.09462759462759462 | 0.14583608097988843 | 0.47595809229468705 | FAIL |
| release:diabetes_model.joblib | `1559a7497248cac58785938cc6aeee7985158187c64c04b3daf501c6cc64a9ac` | https://openml.org/data/v1/download/37/diabetes.arff / NEW INDEPENDENT EVALUATION | 768 / 268 | 0.3489583333333333 | 1.0 | 0.3489583333333333 | 0.5173745173745173 | 0.5355522388059701 | FAIL |
| release:liver_disease_model.joblib | `03e8315d7bcf9e2813286ea67128f291fad9dafb3389260de451fc5b70d71972` | https://archive.ics.uci.edu/static/public/225/data.csv / NEW INDEPENDENT EVALUATION | 583 / 416 | 0.2864493996569468 | 0.0 | 0.0 | 0.0 | 0.6121315062183326 | FAIL |

CKD used UCI Chronic Kidney Disease (400 records), diabetes used OpenML Pima (768), liver used UCI ILPD (583). The CXR model used 234 official CheXpert validation images from 200 patients; image paths were hashed locally and patient overlap with the local training CSV was zero. No image data were added to Git. Exact per-class results and cluster-bootstrap 95% intervals are in the JSON/CSV. These benchmarks assess the exact saved artifacts and do not establish clinical readiness.

Heart historical metrics were reproduced on 122 rows, but that replay is invalid as independent evidence because 86 duplicate feature rows crossed the split and preprocessing leakage was confirmed; it is reported separately as a historical reproduction and FAIL. No compatible independent evaluation was available for remaining blocked models because of task/schema mismatch, missing labels/split evidence, absent authorized data, or unresolved overlap.
