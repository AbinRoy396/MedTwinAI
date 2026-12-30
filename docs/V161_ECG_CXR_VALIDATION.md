# v1.6.1 ECG and chest X-ray validation

## ECG

The release PTB-XL checkpoint `ecg_model_ptbxl.pt` strictly loads and its artifact hash is verified, but is **BLOCKED** for predictive replay because the release checkpoint's exact held-out record list, labels, patient-level split identity, and preprocessing manifest are not present. The separate Phase 22 ECG checkpoint did replay against its recorded holdout: 48 samples, accuracy 0.7083, sensitivity 0.5833, precision 0.7778, F1 0.6667. That research checkpoint's result cannot be transferred to the release checkpoint. Patient-level independence of the release split, class-wise sensitivity/AUROC/PR-AUC, and release false negatives are NOT VERIFIED.

## Chest X-ray

The release CheXpert DenseNet121 strictly loads, but authorized CheXpert images and patient-level holdout IDs are unavailable locally. It remains **BLOCKED**. No duplicate-image screen or release-checkpoint sensitivity/specificity can be calculated. The separate Phase 22 PneumoniaMNIST checkpoint replayed on its recorded test set (449 samples; accuracy 0.8352, sensitivity 0.9662, precision 0.7981, F1 0.8741); this is an internal research benchmark with a different model, dataset, labels, and resolution, not external validation of CheXpert. Obtain approved datasets and exact split IDs before replay. No clinical generalization claim is supported.
