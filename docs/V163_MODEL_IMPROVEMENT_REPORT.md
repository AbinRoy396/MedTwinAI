# Candidate experiments

| Artifact | Selected | Development N | Development accuracy | New N | Paired original | Candidate |
|---|---|---:|---:|---:|---:|---:|
| v163_ckd.joblib | trees | 300 | 0.997 | — | — | — |
| v163_pima.joblib | logit | 576 | 0.740 | — | — | — |
| v163_ilpd.joblib | logit | 323 | 0.653 | — | — | — |
| v163_heart.joblib | logit | 242 | 0.810 | — | — | — |
| v163_stroke.joblib | logit | 4361 | 0.716 | 5583 | 0.640 | 0.727 |
| v163_ecg.joblib | logit | 1447 | 0.785 | 24 | 0.708 | 0.750 |

Five stratified development folds compared regularized logistic regression with ExtraTrees by out-of-fold AUROC. The threshold maximized the lower of sensitivity and specificity, then their sum. Development estimates include selection bias. Candidates were saved and hashed before the two separate comparisons. The four other development pools need new independent data. CKD uses the public encoding, including good appetite as 1.

On [NHANES 2013–14](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2013/DataFiles/MCQ_H.htm), missed prior strokes increased from 22 to 38 while false positives fell from 1,987 to 1,486. Reject the operating point. [PTB-XL](https://physionet.org/content/ptb-xl/1.0.3/) used verified local records outside the original subset, one per patient. Train folds 1–8, test fold 10. Seven invalid or unverified test files and one ambiguous label were excluded. ECG gained one correct decision, with worse specificity, average precision and ECE. Too small to accept. No additional fitting after test inspection.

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

The research gate requires balanced accuracy and AUROC above 0.5, positive sensitivity and specificity, and no detected cross-split contamination or preprocessing leakage. These are minimal technical checks selected for this audit. They do not establish clinical utility. 80% is a development target. Dataset pins freeze the first fresh run for replay. Original data availability and patient identity vary.

Accuracy intervals use 1,000 percentile bootstrap draws with seed 163 by subject when available, otherwise by row. Repeats can make row intervals optimistic. Intervals on leaked splits describe only the replay. ECE uses ten equal bins. AUPRC uses average precision. Confusion order is TN, FP, FN, TP. A dash or null indicates missing evidence or an undefined denominator. Precision is undefined with no predicted positives. Strict macro precision is undefined if any constituent is undefined. Multilabel accuracy averages label decisions. See exact match and individual labels in JSON.

For a complete record join the row numbers in [fresh results](../ai/evaluation/v163_full_revalidation/fresh_evaluation_results.json), [inventory](../ai/evaluation/v163_full_revalidation/model_inventory.json), [data and splits](../ai/evaluation/v163_full_revalidation/dataset_provenance.json) and [experiments](../ai/evaluation/v163_full_revalidation/model_improvement_experiments.json) using the parents array. These contain ordered inputs, preprocessing, hashes, sample and subject counts, uncertainty, limitations and comparisons.

Run at repository root using the versions in reproducibility_manifest.json (Python, NumPy, pandas, sklearn, joblib, Torch in order). Supply V163_PARENT containing MedTwinAI-phase19, phase21, phase22, phase25 and v15 directories with their original names, V163_UCI with diabetes.arff and processed.*.data, ignored ai/data/raw sources and V163_PRIVATE outside Git for candidates, CDC files and private NPZ outputs. Preserve the original file layout. The default parent is D:/ and the private directory is D:/MedTwinAI-v163. Only aggregate evidence belongs in Git.

~~~powershell
python -m scripts.v163_run
python -m scripts.v163_candidates
python -m scripts.v163_report
python -m pytest backend/tests -q
~~~
