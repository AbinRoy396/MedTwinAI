# v1.6.3 results

**Partial.** All 28 hashes and loads verified. 21 artifacts produced predictions, including 18 benchmark runs, two contaminated heart reconstructions and one exploratory release ECG probe. Seven lacked defensible inputs or targets. 14 technical passes, six failures, eight blocked. Nine of 18 benchmark accuracies reach 80%. Nine fall below. Counting all raw scores would add three inadmissible results above 80%. No clinical promotion.

¹ The original columns describe the primary run. Candidate accuracies use new cohorts. Compare only against the paired originals in the improvement report.

| # | Model | Original accuracy | Improved accuracy¹ | Sensitivity | Specificity | Precision | F1 | AUROC | Evaluation status | Evidence |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| 1 | release:ckd_model.joblib | 0.620 | — | 0.992 | 0.000 | 0.623 | 0.765 | 0.327 | FAIL | UCI 336 |
| 2 | release:ckd_public.joblib | 0.990 | — | 0.984 | 1.000 | 1.000 | 0.992 | 1.000 | PASS | UCI 336 |
| 3 | release:cxr_model_chexpert.pt | 0.572 | — | 0.429 | 0.571 | — | 0.146 | 0.476 | FAIL | CheXpert v1.0 |
| 4 | release:diabetes_model.joblib | 0.349 | — | 1.000 | 0.000 | 0.349 | 0.517 | 0.536 | FAIL | Pima 37 |
| 5 | release:diabetes_public.joblib | 0.719 | — | 0.776 | 0.688 | 0.571 | 0.658 | 0.824 | PASS | Pima 37 |
| 6 | release:ecg_model_ptbxl.pt | 0.829 | — | 0.553 | 0.883 | 0.647 | 0.559 | 0.850 | BLOCKED | PTB-XL probe only |
| 7 | release:fusion_model_gbdt.joblib | — | — | — | — | — | — | — | BLOCKED | Unavailable |
| 8 | release:heart_disease_benchmark.joblib | 0.802 | — | 0.762 | 0.824 | 0.708 | 0.734 | 0.835 | PASS | Hungary |
| 9 | release:heart_disease_model.joblib | 0.934 | — | 0.929 | 0.939 | 0.929 | 0.929 | 0.992 | FAIL | Leaked replay |
| 10 | release:liver_disease_model.joblib | 0.286 | — | 0.000 | 1.000 | — | 0.000 | 0.612 | FAIL | ILPD |
| 11 | release:liver_disease_public.joblib | 0.671 | — | 0.578 | 0.902 | 0.937 | 0.715 | 0.752 | PASS | ILPD |
| 12 | release:medication_adr_model.joblib | — | — | — | — | — | — | — | BLOCKED | Unavailable |
| 13 | release:medication_ddi_model.joblib | — | — | — | — | — | — | — | BLOCKED | Unavailable |
| 14 | release:medication_outcome_model.joblib | — | — | — | — | — | — | — | BLOCKED | Unavailable |
| 15 | release:pneumonia_model.joblib | — | — | — | — | — | — | — | BLOCKED | Unavailable |
| 16 | release:pneumonia_public.joblib | 0.873 | — | 0.974 | 0.705 | 0.846 | 0.906 | 0.924 | PASS | PneumoniaMNIST 28 |
| 17 | release:sepsis_model.joblib | — | — | — | — | — | — | — | BLOCKED | Unavailable |
| 18 | release:stroke_model.joblib | — | — | — | — | — | — | — | BLOCKED | Unavailable |
| 19 | release:tabular_model_hgb.joblib | 0.902 | — | 0.929 | 0.879 | 0.867 | 0.897 | 0.963 | FAIL | Leaked reconstruction |
| 20 | research-v15:sepsis | 0.816 | — | 0.429 | 0.819 | 0.013 | 0.024 | 0.719 | PASS | PhysioNet 2019 B |
| 21 | research-v15:stroke | 0.624 | 0.727 | 0.783 | 0.617 | 0.081 | 0.147 | 0.751 | PASS | NHANES 2015-16 |
| 22 | research:phase22-ckd-extratrees | 0.970 | — | 0.952 | 1.000 | 1.000 | 0.975 | 1.000 | PASS | UCI Chronic Kidney Disease |
| 23 | research:phase22-diabetes-529-extratrees | 0.829 | — | 0.955 | 0.605 | 0.810 | 0.877 | 0.958 | PASS | UCI Early Stage Diabetes Risk Prediction |
| 24 | research:phase22-ilpd-extratrees | 0.762 | — | 0.804 | 0.659 | 0.854 | 0.828 | 0.781 | PASS | UCI Indian Liver Patient Dataset |
| 25 | research:phase22-pneumoniamnist-cxr | 0.835 | — | 0.966 | 0.645 | 0.798 | 0.874 | 0.915 | PASS | PneumoniaMNIST 28 |
| 26 | research:phase22-ptbxl-ecg | 0.708 | 0.750 | 0.583 | 0.833 | 0.778 | 0.667 | 0.781 | PASS | PTB-XL 1.0.3 |
| 27 | research:sepsis_research_v1 | 0.848 | — | 0.364 | 0.854 | 0.027 | 0.051 | 0.638 | PASS | PhysioNet 2019 hours <=48 |
| 28 | research:stroke_status_research_v1 | 0.848 | — | 0.360 | 0.864 | 0.080 | 0.131 | 0.816 | PASS | NHANES 2017-18 |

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
