# Phase 19 imaging experiment scope

Two isolated classification experiments use compact, from-scratch architectures on fixed source data. They use separate train, validation and test sets. Checkpoints are offline artifacts and do not participate in production inference. Reported test measures are retrospective.

- Lung uses official 28x28 pediatric PneumoniaMNIST train/validation/test. A conservative two-bit difference-hash filter removes validation examples close to training hashes and test examples close to training or retained validation hashes. It alters the evaluation population and cannot verify either duplicates or patient independence. Image input is grayscale uint8, converted to float and divided by 255, with shape `(1, 28, 28)`. It is unsuitable for adult or full-resolution deployment claims.
- Heart ECG uses PTB-XL v1.0.3 100 Hz signals, 12 named leads, 1,000 samples per lead, and header-calibrated mV. The subset uses official folds and unique patient IDs. Its compact network predicts whether a record has an abnormal diagnostic superclass under the defined label rules. Balancing the subset alters observed prevalence. This is a binary task that differs from the older checkpoint's five labels.
- Kidney CT is prepared but not trained. The synthetic slice transform enforces HU and the kidney/tumor/cyst mask label set, nearest-neighbor masks and a bounded resolution. For an approved KiTS cohort, validate the volume orientation and allocate whole subjects to splits before extracting slices. Report kidney and tumor Dice/IoU separately, plus empty-mask policies. No CKD prediction follows from lesion masks.
- Liver CT is prepared but not trained. The same bounded transform has a separate liver/lesion mask contract. Respect each dataset's label notes and deduplicate overlaps across LiTS/MSD releases. Train a compact 2D 128x128 baseline on patient-wise partitions only after approved data access. No generalized liver disease prediction follows from these masks.
- Echocardiography, kidney ultrasound, liver ultrasound, cardiac CT and cardiac MRI were not attempted. They need separate licensed datasets, labels and storage/compute approval.

Reproduction commands use `python -m scripts.phase19_ptbxl D:/MedTwinAI-phase19/data/ptbxl` and `python -m scripts.phase19_imaging ecg|cxr <local-source.npz> <output.pt> --device cpu`. Each experiment records the dataset and checkpoint SHA-256, diagnostic metrics, seed, time, counts, and baseline. Train and validation metrics do not turn a research fit into a release artifact.

## Measured CPU runs

Both fits used PyTorch `2.7.1+cpu`, eight epochs, seed 1907, Adam and a fixed academic 0.5 cutoff. Weights were initialized from scratch. Checkpoint selection used validation AUROC. Confusion counts are TN / FP / FN / TP.

| Experiment | Test n | Accuracy | Precision | Sensitivity | Specificity | F1 | AUROC | AP | Brier | Confusion |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| PTB-XL compact 1D CNN | 48 | .708 | .778 | .583 | .833 | .667 | .781 | .782 | .227 | 20 / 4 / 10 / 14 |
| Pediatric CXR compact 2D CNN, filtered | 449 | .835 | .798 | .966 | .645 | .874 | .914 | .904 | .131 | 118 / 65 / 9 / 257 |
| Existing pediatric artifact, same filtered test | 449 | .855 | .819 | .970 | .689 | .888 | .920 | .908 | .140 | 126 / 57 / 8 / 258 |

The ECG fit and evaluation took 0.45 s, with 3.05 s measured wall time inside the experiment including data and model setup. The CXR fit and evaluation took 10.49 s, and 13.46 s wall time including the overlap screen. CXR excluded 131/524 validation and 175/624 test images by the predeclared rule; the full released training split contained 4,708. Replay on the original official test returned .873 accuracy for the existing artifact. The screen is an image similarity heuristic and cannot certify patient independence. No CUDA memory was allocated by either fit.

- Latest verified ECG checkpoint SHA-256 `179c820d2ac39735f488c1037c9bde9e464370cead3136105e234d59340a08a8`.
- Latest verified CXR checkpoint SHA-256 `a1e08a41aee3772e891cd02763fd60a840ec209acea92f38865cfe399b85eebd`.

Existing and new tasks differ. The five-output optional ECG checkpoint is a different experiment from the binary fit above; its sample lineage does not establish that the selected records here are independent of its training set.

The latest CPU-only run JSON records 0.50 s for ECG fit/evaluation and 10.46 s for CXR fit/evaluation; no GPU time or VRAM was used. Repeat-run state dictionaries were equal tensor by tensor for both models despite different serialized checkpoint hashes. These short runtimes are local experimental measurements, not throughput or deployment estimates.

| Organ/task | Status | Evidence and remaining blocker |
| --- | --- | --- |
| Lung, pediatric CXR | **Trained and evaluated** | Compact 28x28 binary classifier, patient independence not verifiable; pediatric-only source and similarity filtering limit interpretation. |
| Heart, PTB-XL ECG | **Trained and evaluated** | Compact 12-lead 100 Hz binary classifier on official patient-grouped folds; small balanced subset and task-specific labels limit interpretation. No claim of diagnosing all heart disease. |
| Kidney CT | **Prepared but not trained** | Synthetic preprocessing and shape/metric checks only. KiTS23 data were not acquired; no evidence about CKD. |
| Liver CT | **Prepared but not trained** | Synthetic preprocessing and shape/metric checks only. LiTS/MSD data were not acquired; no evidence about general liver disease. |
| Echocardiography, cardiac CT/MRI, kidney/liver ultrasound | **Not attempted** | No suitable approved data or bounded task was selected for this run. |

Checkpoint hashes identify the latest files under the external results directory; no imaging checkpoint was integrated into the registry or production API. Kidney/liver segmentation has no cohort-level Dice/IoU result because no real labeled dataset was acquired.
