# Phase 23 dataset manifest and access decisions

## Acquisitions this phase

**No dataset was downloaded in Phase 23.** Existing Phase 19/21 files were reused only for integrity and held-out replay checks. They remain outside Git. Their current file sizes and source hashes are in [Phase 22 dataset manifest](PHASE22_DATASET_MANIFEST.md).

| Existing dataset | Verified location | Phase 22 use | Phase 23 action |
|---|---|---|---|
| UCI CKD, CC BY 4.0, 400 rows | `D:\MedTwinAI-phase19\data\ckd.csv` (45,092 bytes) | CPU tabular fit | Reused for prediction-only test replay |
| UCI Early Stage Diabetes 529, CC BY 4.0, 520 survey rows | `D:\MedTwinAI-phase21\data\diabetes_early_stage.csv` (34,682 bytes) | CPU grouped-feature-profile fit | Reused for prediction-only test replay |
| UCI ILPD, CC BY 4.0, 583 raw rows | `D:\MedTwinAI-phase19\data\ilpd.csv` (23,817 bytes) | CPU tabular fit after exact-duplicate removal | Reused for prediction-only test replay |
| PTB-XL 1.0.3 subset, CC BY 4.0 | `D:\MedTwinAI-phase19\data\ptbxl\benchmark-subset-v1.npz` (4,193,262 bytes) | CUDA ECG fit; patient-grouped subset | Reused for CPU checkpoint replay |
| PneumoniaMNIST, CC BY 4.0 | `D:\MedTwinAI-phase19\data\pneumoniamnist.npz` (4,170,669 bytes) | CUDA compact 28×28 pediatric CXR fit | Reused for CPU checkpoint replay |

Phase 22 logs contain the dataset file hashes and exact partitions. Phase 23 recomputed source hashes before re-evaluation; no rows, labels, or test scores were fabricated.

## Candidates not acquired

| Candidate | Official source / access and license evidence | Task and blocker |
|---|---|---|
| PhysioNet 2019 sepsis challenge | [Official challenge page](https://physionet.org/challenge/2019/) reports 40,336 subjects and a 42 MB training database. The [release license](https://physionet.org/content/challenge-2019/1.0.0/LICENSE.txt) is ODbL, not an unrestricted public-domain grant; attribution/share-alike obligations must be preserved. | Candidate for retrospective hourly sepsis prediction; label timing is shifted relative to onset. No dataset downloaded because this phase did not start new training and no prediction-time/observation-window protocol was locked. |
| ARIC | [BioLINCC study page](https://biolincc.nhlbi.nih.gov/studies/aric/) reports cohort and stroke follow-up through 2023; researcher registration and a data request are required. | Relevant to incident stroke with follow-up; controlled-access approval and endpoint/censoring plan unavailable. No download. |
| KiTS23 | [Official challenge](https://kits-challenge.org/kits23/) reports 489 training and 110 test cases. The [official repository](https://github.com/neheller/kits23) identifies CC BY-NC-SA 4.0 data terms. | Kidney tumor segmentation, not CKD. Release download size and local patient-grouped preprocessing budget were not verified against the 2 GB automatic-acquisition limit. No download. |
| Medical Segmentation Decathlon Task03 | [Official challenge page](https://medicaldecathlon.com/) reports 201 liver CT volumes (131 train, 70 test) and CC BY-SA 4.0. | Liver/tumor segmentation, not general liver disease. Exact archive size and overlap with other sources were not verified; no download. |
| LiTS | Historical liver/tumor segmentation source; secondary mirrors report CC BY-NC-SA 4.0. | Release-specific official terms and overlap with MSD were not independently resolved in this phase; no download. |

No credentials, registration, data-use agreement or license condition was bypassed. No remote data or patient document was sent to an external service. No further approval was needed for the verification-only replay of already-acquired local research files.
