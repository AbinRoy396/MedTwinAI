# Phase 19 dataset manifest

Download plan recorded before acquisition. Approved small datasets are stored in `D:/MedTwinAI-phase19/data`, outside Git. The workspace drive had about 137 GB free before setup. Source archives are pinned to the earlier manifest hashes where available.

| Area | Official source and rights | Expected size, task, and plan |
| --- | --- | --- |
| CKD | [UCI CKD](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease), CC BY 4.0 | Processed CSV under 0.1 MB. Missingness-only and restricted feature audits; 400 release rows, no patient groups or reliable timing. |
| Liver tabular | [UCI ILPD](https://archive.ics.uci.edu/dataset/225/ilpd), CC BY 4.0 | Processed CSV under 0.1 MB. Sensitivity-oriented baselines; 583 release rows, patient groups unavailable. |
| Heart tabular | [UCI Heart Disease](https://archive.ics.uci.edu/dataset/45/heart+disease), CC BY 4.0 | Four processed site files under 0.1 MB total. Fixed artifact replay with original sites, no patient linkage across sites. |
| Lung | [MedMNIST](https://medmnist.com/) and [official PneumoniaMNIST archive](https://zenodo.org/records/10519652), CC BY 4.0 | 4.2 MB. Pediatric 28x28 pneumonia classification, with official splits and overlap screening. No patient IDs supplied. |
| Heart ECG | [PTB-XL 1.0.3](https://physionet.org/content/ptb-xl/1.0.3/), review official license and exact download size first | Consider a bounded 100 Hz subset and official patient-grouped folds for ECG classification. |
| Diabetes | [OpenML 37](https://www.openml.org/d/37) | Exact dataset reuse rights unresolved. Acquisition deferred. |
| Sepsis | [PhysioNet Challenge 2019](https://physionet.org/content/challenge-2019/1.0.0/) | Outcome-labeled time series candidate. Temporal prediction protocol remains required; deferred. |
| Stroke | [BioLINCC ARIC](https://biolincc.nhlbi.nih.gov/studies/aric/) | Controlled access; no download. Incident outcome and follow-up data needed. |
| Kidney segmentation | [KiTS23](https://kits-challenge.org/kits23/) | Contrast CT tumor/organ masks, not CKD labels. Full task exceeds initial storage/download scope. |
| Liver segmentation | [Medical Segmentation Decathlon](https://medicaldecathlon.com/) and [LiTS](https://pmc.ncbi.nlm.nih.gov/articles/PMC10631490/) | Organ and lesion masks, not liver disease prediction. Full datasets exceed initial scope or require access/terms verification. |
| Other heart/lung imaging | [EchoNet-Dynamic](https://echonet.github.io/dynamic/), [NIH ChestX-ray14](https://nihcc.app.box.com/v/ChestXray-NIHCC) | Large or access/terms-limited collections; no acquisition. |

PTB-XL 1.0.3 is publicly accessible under CC BY 4.0. The full archive is 1.7 GB compressed and 3.0 GB extracted. Phase 19 will request only release metadata, SHA-256 manifest and up to 240 official `records100` pairs from the provider-linked AWS Open Data bucket. Budget 25 MB, stored in `D:/MedTwinAI-phase19/data/ptbxl`. Task: binary documented ECG normal superclass versus an abnormal diagnostic superclass, with patient-unique sampling and official fold separation. No identifiers enter the training tensors or experiment report.

## Acquired and verified

| Source asset | Download bytes | SHA-256 |
| --- | ---: | --- |
| UCI processed CKD | 45,092 | `0eeea8d17f5ad8792d854999d6ddf1602ec4e116616f6ccdfdaef0ba8109e694` |
| UCI processed ILPD | 23,817 | `dbb065e6bf2b226b6d9c04f066ddc0b45173861dfb3a4df83f3710d3927ef5de` |
| PneumoniaMNIST 28x28 | 4,170,669 | `e1792d3f03751cb101e99f19a63b3c1941436c988665f47853417b05be250cd8` |
| PTB-XL metadata and selected WFDB pairs | 20,203,314 | 435 source files. The loader verified processed metadata and each selected record/header against the release checksum list. The derived subset SHA-256 is `93807d9db86faa9b4f41339f02913f57f951bf69570e966522b9276cd65ed610`. |

PTB-XL subset contains 216 different patients by release ID, each contributing one selected record. Official folds 1–8, 9 and 10 provide 128 training, 40 validation and 48 test records, respectively. Mixed normal/abnormal superclass labels were excluded. Sampling is balanced by label inside each partition, so scores and calibration cannot be interpreted as deployment population estimates. The provider's metadata CSV is used offline only. Patient IDs and report text are excluded from model training inputs.

## Final acquisition status and limitations

All downloaded data were kept under `D:/MedTwinAI-phase19/data`, outside Git. The total new acquisition was far below the 5 GB task cap; no dataset exceeded 2 GB and the drive retained approximately 133.3 GB free after setup. UCI CKD and ILPD, PneumoniaMNIST, and the selected PTB-XL subset were obtained from the listed official sources. Dataset checksums are recorded above or in the local run JSON/loader manifest. The CKD and ILPD files contain 400 and 583 rows, respectively; neither supplies patient identifiers or reliable feature/outcome timing. The released PneumoniaMNIST split has 4,708/524/624 train/validation/test images, but no patient IDs. The selected PTB-XL records have verified release patient IDs and official fold separation; the subset has one record per patient.

No diabetes data were acquired because exact OpenML 37 reuse terms remain unresolved. No PhysioNet sepsis or controlled-access stroke cohort was acquired; temporal endpoint design and/or credentialing and data-use approval are prerequisites. KiTS23, LiTS, MSD, EchoNet-Dynamic, NIH ChestX-ray14, MIMIC-CXR, and other large or restricted datasets were not downloaded because their access, size, license, privacy, or patient-grouping conditions require further review or approval. Synthetic arrays were used only to test kidney/liver preprocessing and segmentation metrics, not as clinical data or model performance.

The PTB-XL selected subset was assembled from 435 provider-linked source files (20,203,314 source bytes). Its derived subset SHA-256 is `93807d9db86faa9b4f41339f02913f57f951bf69570e966522b9276cd65ed610`. The ECG task is binary normal-superclass versus abnormal-diagnostic-superclass classification, not a diagnosis of every cardiac disease. Balanced sampling means its test metrics do not represent clinical prevalence. Pneumonia image hash screening removed 131 validation and 175 test images under a predeclared similarity rule; it does not establish patient independence or prove every duplicate was detected.
