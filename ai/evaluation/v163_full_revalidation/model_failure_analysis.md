# Error review

### 1. release:ckd_model.joblib

Poor appetite is 1 in the generator, reversed from the public loader. Corrected before scoring. The generator independently permutes labels. All negatives misclassified even after correction. Replace with observed CKD training.

Candidate — v163_ckd.joblib.

### 3. release:cxr_model_chexpert.pt

Checkpoint version identifies a development stub. Every label has a constant decision at 0.5. No usable training images in the staged CheXpert train directory. Validation images were excluded from development. Obtain licensed training studies and a separate test site.

Candidate — none.

### 4. release:diabetes_model.joblib

The generated labels were shuffled independently. All 768 Pima records classified positive. Zero measurements in five physiologic columns are missing by the public loader contract. Replace synthetic supervision.

Candidate — v163_pima.joblib.

### 5. release:diabetes_public.joblib

Pima logistic pipeline uses median imputation and a saved cutoff. Discrimination persists but 39 false positives and 15 misses limit accuracy. Compared missing indicators and nonlinear trees on development folds.

Candidate — v163_pima.joblib.

### 6. release:ecg_model_ptbxl.pt

Five findings can co-occur. Exploratory per-label accuracy overstates exact agreement. No patient exclusions can be established against this checkpoint. Binary ECG candidate applies only to row 26.

Candidate — none.

### 9. release:heart_disease_model.joblib

The fitted feature order differs from the bundle. Using imputer order reconstructs 86 cross-split repeats among 122 test rows. Both preprocessing steps used all rows. Rebuild from one copy.

Candidate — v163_heart.joblib.

### 10. release:liver_disease_model.joblib

The ILPD mapping is Selector 1 positive, male 1. Synthetic training shuffles labels and has a different class prior. All 416 cases missed. Replace generated supervision.

Candidate — v163_ilpd.joblib.

### 11. release:liver_disease_public.joblib

Only four false positives but 43 misses. Threshold and class imbalance favor specificity. Compared fold-local logistic and trees using the smaller common development pool.

Candidate — v163_ilpd.joblib.

### 19. release:tabular_model_hgb.joblib

The 13 columns match Cleveland. Seed 42 stratification, full-data imputation and training-only scaling reproduce all 303 probabilities with a cloned HGB. Training-only medians differ. This is strong reconstruction evidence, with no original split seal. Reject for preprocessing leakage.

Candidate — v163_heart.joblib.

### 20. research-v15:sepsis

One landmark after six observed rows, label at row 18 among initially negative stays. 237 false alerts and four missed events. Median seven hours to first positive label among hits. No clinical onset time.

Candidate — none.

### 21. research-v15:stroke

Historical survey status has low prevalence. The low original threshold produces 407 false positives. Tested missing indicators and balanced operating points, preserving the prior-stroke endpoint.

Candidate — v163_stroke.joblib.

### 23. research:phase22-diabetes-529-extratrees

56 repeated feature vectors inside the holdout reduce effective sample diversity. Identical vectors were grouped across splits.

Candidate — none.

### 24. research:phase22-ilpd-extratrees

Small ILPD holdout. ExtraTrees misses 20 positives and flags 14 negatives. Different split from public liver. The development comparison excludes both historical tests.

Candidate — v163_ilpd.joblib.

### 26. research:phase22-ptbxl-ecg

Only 48 balanced patients and ten false negatives. Tested larger patient-separated training folds and voltage and difference summaries. Normal versus other diagnostic superclass only.

Candidate — v163_ecg.joblib.

### 27. research:sepsis_research_v1

13 of 15 positive patients had a detected positive hour. 221 of 345 negative patients were flagged. Hourly label classification within ICU hours 1–48 uses current and trailing measurements. Clinical lead time cannot be inferred from shifted labels.

Candidate — none.

### 28. research:stroke_status_research_v1

Prior stroke is uncommon. The model misses 16 positives despite high accuracy. Survey status cannot establish incident risk.

Candidate — none.
