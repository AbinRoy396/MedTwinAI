# Phase 21 dataset manifest

Research datasets and checkpoints remain outside Git. Existing Phase 19 data are reused without redownloading.

## Existing Phase 19 datasets reverified

| Dataset | Official source / license | Local path | Bytes and SHA-256 | Task, grouping and limitations |
|---|---|---|---|---|
| UCI Chronic Kidney Disease | [UCI CKD](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease), CC BY 4.0 | `D:/MedTwinAI-phase19/data/ckd.csv` | 45,092; `0eeea8d17f5ad8792d854999d6ddf1602ec4e116616f6ccdfdaef0ba8109e694` | 400-row tabular classification. No patient IDs or reliable feature/outcome timing. |
| UCI Indian Liver Patient Dataset | [UCI ILPD](https://archive.ics.uci.edu/dataset/225/ilpd), CC BY 4.0 | `D:/MedTwinAI-phase19/data/ilpd.csv` | 23,817; `dbb065e6bf2b226b6d9c04f066ddc0b45173861dfb3a4df83f3710d3927ef5de` | 583-row tabular label task; no patient IDs. |
| PneumoniaMNIST | [Official MedMNIST/ZENODO archive](https://zenodo.org/records/10519652), CC BY 4.0 | `D:/MedTwinAI-phase19/data/pneumoniamnist.npz` | 4,170,669; `e1792d3f03751cb101e99f19a63b3c1941436c988665f47853417b05be250cd8` | Pediatric 28×28 CXR binary classification; official image splits, no patient IDs. |
| PTB-XL 1.0.3 bounded subset | [PhysioNet PTB-XL](https://physionet.org/content/ptb-xl/1.0.3/), CC BY 4.0 | `D:/MedTwinAI-phase19/data/ptbxl/benchmark-subset-v1.npz` | 4,193,262; `93807d9db86faa9b4f41339f02913f57f951bf69570e966522b9276cd65ed610` | 216 unique patients, one record per patient; official folds; balanced binary ECG task is not general heart diagnosis. |

SHA-256 and exact file sizes were rechecked against the Phase 19 manifest during Phase 21. The subset's source archive comprised 435 source files and 20,203,314 bytes. The cached subset is reused in Phase 21.

## Additional dataset acquisition record

| Dataset | Official URL | Rights / size evidence | Intended task | Planned destination | Status |
|---|---|---|---|---|---|
| UCI Early Stage Diabetes Risk Prediction (dataset 529) | [Dataset page](https://archive.ics.uci.edu/dataset/529/early+stage+diabetes+risk+prediction+dataset); [official CSV](https://archive.ics.uci.edu/static/public/529/data.csv) | UCI page states CC BY 4.0 and 520 instances; repository listing reports 33.9 KB. Acquired CSV: 34,682 bytes; SHA-256 `f6bf14c5d2e939feccd78750da2542f131b78d80355ccf35f29554b1f03fcb97`. | Separate symptom-survey classification benchmark. Do not equate its survey labels with lab-confirmed prospective diabetes prediction or compare directly with Pima benchmark scores. No patient identifiers are declared. | `D:/MedTwinAI-phase21/data/diabetes_early_stage.csv` | Downloaded after recording source, CC BY 4.0 terms, estimate, task, and destination; size bounded and checksum recorded. |

The acquired file parsed as 520 rows, 17 columns, 320 positive and 200 negative labels, with no missing values. Grouping by all 16 feature values found 251 unique feature vectors and 269 repeated rows; no vector had conflicting labels. No patient identifiers were supplied. The file was used for grouped-split research experiments only.

## Phase 21 acquisition summary

The UCI dataset 529 CSV was the only new Phase 21 download (34,682 bytes). Phase 19 CKD, ILPD, PTB-XL and PneumoniaMNIST files were reused from their existing external storage and reverified by checksum. No new NIH CXR, sepsis, stroke, KiTS23, LiTS or MSD data were downloaded. Dataset rights and access blockers above remain unchanged.

## Not acquired / blocked

| Dataset area | Candidate/source and current access evidence | Status and reason |
|---|---|---|
| Sepsis | [PhysioNet Challenge 2019](https://physionet.org/content/challenge-2019/1.0.0/), ODbL database license. | No acquisition in this phase pending access verification, explicit prediction-time/label protocol and confirmation of local cohort grouping and feasible download size. Do not use the synthetic estimator as cohort evidence. |
| Stroke risk | [ARIC/BioLINCC](https://biolincc.nhlbi.nih.gov/studies/aric/) has longitudinal outcomes but requires a request and governs data use. | Not acquired; no approved account/request or data-use authorization was supplied. |
| Heart-disease tabular benchmark | [UCI Heart Disease](https://archive.ics.uci.edu/dataset/45/heart+disease), CC BY 4.0. | No new Phase 21 acquisition or tabular fit. No raw file was found under the Phase 19 data directory; historical site-replay metrics are separate evidence. Phase 21's heart-category experiment uses the existing PTB-XL ECG subset, not the legacy seven-feature heart classifier. |
| Kidney imaging | KiTS23 challenge training data, CC BY-NC-SA 4.0, 489 train and 110 test cases. | Not acquired. Full CT collection size and download terms were not verified against the task's 2 GB automatic cap; kidney tumor segmentation is not CKD diagnosis. |
| Liver imaging | Medical Segmentation Decathlon Task03 / LiTS. | Not acquired. The reported MSD liver archive is far above the 2 GB automatic limit; no large download was attempted. Segmentation is not liver-disease classification. |
| Higher-resolution lung imaging | NIH ChestX-ray14 and other collections. | Not acquired; access/terms, size, patient grouping and exact task need further assessment. |

Phase 21 download limits remain 2 GB per dataset, 5 GB cumulative additional data, and at least 20 GB free disk after acquisition. No raw dataset is stored under Git.
