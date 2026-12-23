# V3.2 training register

Five tabular studies each saved five fold bundles. Robust logistic regression C=.25, median imputation with indicators, balanced forest with 120 trees and leaf minimum 5, histogram boosting with 7 leaves and 60 iterations at .06. Compare equal mean with inner out-of-fold logistic calibration C=10. Fixed configurations limit selection bias. Only cutoffs optimized for sensitivity at inner specificity ≥.75. No broad hyperparameter search or final refit.

One PTB-XL binary ECG study saved five multiscale CNN folds with kernels 7/25, lead dropout .08, dropout .15, AdamW .002, eight epochs. RTX 4050 peak allocation 222820352 bytes. Fold training took about 12.7 seconds combined. No CPU/GPU threshold disagreements on replay. Reject for excess misses. No five-label transfer.

All six families remain private under D:/MedTwinAI-v32/development. Each task JSON manifest or ecg_training.json gives exact fold hashes and sizes. No confirmation-ready model or accepted replacement.
