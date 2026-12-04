# Phase 22 dataset manifest

All Phase 22 experiments reused local, previously acquired research files. **No new dataset was downloaded.** Dataset bytes are outside Git under `D:\MedTwinAI-phase19\data` and `D:\MedTwinAI-phase21\data`. File existence and SHA-256 were rechecked. At the final disk snapshot, C: had 5.79 GiB free and D: had 119.15 GiB free. No new candidate acquisition was selected or attempted; any later eligible download should target D: and preserve the applicable size, licensing, access and free-space limits.

| Dataset | Official source / stated license | Local path, size, SHA-256 | Version / task / verified counts | Grouping and limitations |
|---|---|---|---|---|
| UCI Chronic Kidney Disease | [UCI CKD](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease); CC BY 4.0 | `D:\MedTwinAI-phase19\data\ckd.csv`; 45,092 bytes; `0eeea8d17f5ad8792d854999d6ddf1602ec4e116616f6ccdfdaef0ba8109e694` | 400 rows, 24 features, 250 positive / 150 negative | No patient identifiers or timing; exact rows deduplicated and conflicting-label profiles screened before split; group independence cannot be verified |
| UCI Indian Liver Patient Dataset | [UCI ILPD](https://archive.ics.uci.edu/dataset/225/ilpd); CC BY 4.0 | `D:\MedTwinAI-phase19\data\ilpd.csv`; 23,817 bytes; `dbb065e6bf2b226b6d9c04f066ddc0b45173861dfb3a4df83f3710d3927ef5de` | 583 original rows, 570 unique after 13 exact duplicates; 416 positive / 167 negative before deduplication | No patient identifiers; exact duplicate rows removed, no conflicting labels identified; single-source retrospective label task |
| UCI Early Stage Diabetes Risk Prediction | [UCI dataset 529](https://archive.ics.uci.edu/dataset/529/early+stage+diabetes+risk+prediction+dataset); CC BY 4.0 | `D:\MedTwinAI-phase21\data\diabetes_early_stage.csv`; 34,682 bytes; `f6bf14c5d2e939feccd78750da2542f131b78d80355ccf35f29554b1f03fcb97` | 520 symptom-survey rows, 320 positive / 200 negative; 251 unique feature profiles and 269 repeated rows | Identical feature profiles were kept within a single partition. No patient IDs; survey positives are not prospective clinical outcomes |
| PTB-XL bounded subset | [PTB-XL 1.0.3](https://physionet.org/content/ptb-xl/1.0.3/); CC BY 4.0 | `D:\MedTwinAI-phase19\data\ptbxl\benchmark-subset-v1.npz`; 4,193,262 bytes; `93807d9db86faa9b4f41339f02913f57f951bf69570e966522b9276cd65ed610` | 216 unique patients, 12-lead 100 Hz ten-second records; balanced binary abnormal-record task | Patient identifiers and official folds were retained for the bounded subset; does not diagnose every heart disease |
| PneumoniaMNIST | [Official MedMNIST/ZENODO archive](https://zenodo.org/records/10519652); CC BY 4.0 | `D:\MedTwinAI-phase19\data\pneumoniamnist.npz`; 4,170,669 bytes; `e1792d3f03751cb101e99f19a63b3c1941436c988665f47853417b05be250cd8` | Pediatric grayscale 28×28 binary CXR; original test 624, filtered test 449 | No patient identifiers; difference-hash filtering excluded 131 validation and 175 test images but cannot establish patient independence |

## Not acquired

| Candidate | Access / suitability status |
|---|---|
| UCI Heart Disease tabular | CC BY 4.0 listing exists, but no raw source CSV was present in the inspected Phase 19 data directory. No Phase 22 tabular heart experiment was run. PTB-XL ECG remains a distinct task. |
| Sepsis cohort | PhysioNet Challenge 2019 is a candidate public source, but Phase 22 did not verify an approved local outcome/time protocol or acquire it. Synthetic estimator is not cohort evidence. |
| Stroke-risk cohort | ARIC/BioLINCC requires controlled application and data-use authorization; no access approval was available. |
| Kidney imaging | KiTS23 size and acquisition conditions were not verified against the 2 GB per-dataset automated limit. No CT or ultrasound cohort was downloaded. |
| Liver imaging | LiTS/MSD archive size and overlap/access constraints exceed or remain unresolved against the download limits. No segmentation cohort was downloaded. |
| Additional lung data | NIH/CheXpert/MIMIC access, patient identifiers, size and applicable terms were not newly verified. No additional CXR dataset was acquired. |

Dataset licensing and public accessibility do not establish institutional approval, patient independence, or permission to redistribute derivative artifacts. All Phase 22 experiments were local and research-only.
