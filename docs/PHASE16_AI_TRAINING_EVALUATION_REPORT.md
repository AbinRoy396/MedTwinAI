# Phase 16 research benchmark replay and model readiness

All seven configured release checksums verified through the existing offline registry. Five are historical benchmark artifacts. Stroke and sepsis remain synthetic. Scientific conclusions below are for fixed artifact replay. No models were fit, no clinical thresholds changed, and no clinical inference gate was activated.

## Environment and acquisition

Python 3.12.10, NVIDIA RTX 4050 Laptop GPU with 6,141 MiB VRAM, driver 621.24 and CUDA 13.5 reported by the driver. PyTorch is absent. A compatible Torch CUDA tensor run and optional ECG/CXR checkpoint loads remain unverified. About 137 GB was free on the workspace volume. No GPU or paid training was used.

Processed UCI Heart Disease, CKD and ILPD data were retrieved from the official provider in memory, without copying the raw data into the repository. The respective releases are CC BY 4.0. Replay prints input URLs and SHA-256 hashes. CKD and ILPD require the historical release's dataset SHA-256 and split size before scoring. Heart uses the fitted Cleveland model, excludes exact matches on the seven features and applies the unchanged release threshold. The three remote sites are the historical site sets, so this replay is not an independent new evaluation. Exact feature matches are an imperfect proxy for patient overlap.

[UCI Heart Disease, Janosi et al.](https://archive.ics.uci.edu/dataset/45/heart+disease) · [UCI CKD, Rubini et al.](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease) · [UCI ILPD, Ramana and Venkateswarlu](https://archive.ics.uci.edu/dataset/225/ilpd)

## Observed metrics

Average precision is used for AUPRC. Confusion matrices are in TN, FP, FN, TP order.

| Artifact and split | Rows | Accuracy | Precision | Sensitivity | Specificity | F1 | AUROC | AUPRC | Brier | TN / FP / FN / TP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CKD, original holdout | 100 | .990 | 1.000 | .984 | 1.000 | .992 | 1.000 | 1.000 | .009 | 38 / 0 / 1 / 61 |
| Liver, original holdout | 143 | .671 | .937 | .578 | .902 | .715 | .752 | .907 | .173 | 37 / 4 / 43 / 59 |
| Heart, Hungarian | 293 | .802 | .708 | .762 | .824 | .734 | .835 | .712 | .153 | 155 / 33 / 25 / 80 |
| Heart, Switzerland | 123 | .805 | .960 | .826 | .500 | .888 | .764 | .974 | .157 | 4 / 4 / 20 / 95 |
| Heart, VA | 200 | .730 | .806 | .839 | .412 | .822 | .684 | .853 | .186 | 21 / 30 / 24 / 125 |

CKD missing-feature count alone had AUROC .840 without fitting, which shows a substantial collection signal. Feature timing and independent evidence against leakage remain unavailable. Liver missed 43 of 102 positives. In the dataset's binary gender coding, the measured false-negative counts were 17 of 31 for code 0 and 26 of 71 for code 1. These small, retrospective groups do not establish a population disparity. Heart performance varies across sites. Switzerland included eight negatives and a high prevalence that affects AUPRC. Reported Brier scores do not establish calibration intercept, slope or stability. Confidence intervals, verified patient grouping and prospective validation remain required.

## Research interface and remaining work

The isolated heart endpoint uses exactly seven explicitly supplied inputs and a manifest-approved fitted pipeline. It returns the benchmark positive-class score and binary classification at the release threshold. It does not save the result or send it to clinical readiness or a Twin. The legacy 13-field endpoint is unchanged. Diabetes is historical-only in this run because the exact published dataset reuse terms are unresolved. Stroke and sepsis need suitable time-aligned outcomes before research training on real cohorts.

The lung benchmark concerns low-resolution pediatric pneumonia labels. Optional CXR and ECG inference, echocardiography, kidney CT/ultrasound, and liver CT/MRI/ultrasound have no newly evaluated task-specific model in this phase. Prioritize isolated Torch setup and an appropriate ECG data release, signed artifacts and patient-grouped evaluation. Do not publish hypothetical imaging results. For kidney/liver segmentation, start with a memory-bounded pilot after approving suitable task labels, terms and access.

Reproduction from the repository root uses `python -m scripts.replay_heart_site_benchmark`, `python -m scripts.replay_uci_tabular_benchmarks` and the optional `python -m scripts.replay_pneumonia_benchmark`. These scripts do not write release artifacts.

### PneumoniaMNIST replay

The official MedMNIST file was retrieved in memory (4.2 MB, CC BY 4.0). The fixed release evaluated 624 pediatric 28x28 test images. Accuracy .873, precision .846, sensitivity .974, specificity .705, F1 .906, AUROC .924, average precision .923, and Brier .123. Confusion counts were 165 / 69 / 10 / 380. The exact training-image comparison excluded zero test images. The 64-bit difference-hash screen flagged 172 test images with at least one training image within Hamming distance two. This is a candidate count from a coarse 28x28 screen. It does not establish duplicates or patient overlap. No patient-level independence claim is supported.

[MedMNIST project and license](https://medmnist.com/) · [Official dataset distribution](https://zenodo.org/records/10519652)
