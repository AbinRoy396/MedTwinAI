# Independence review

**Partial.** All 28 hashes and loads verified. 21 artifacts produced predictions, including 18 benchmark runs, two contaminated heart reconstructions and one exploratory release ECG probe. Seven lacked defensible inputs or targets. 14 technical passes, six failures, eight blocked. Nine of 18 benchmark accuracies reach 80%. Nine fall below. Counting all raw scores would add three inadmissible results above 80%. No clinical promotion.

¹ The original columns describe the primary run. Candidate accuracies use new cohorts. Compare only against the paired originals in the improvement report.

Public disease rows use distinct release pipelines. Pima has five zero-as-missing fields, CKD abnormal indicators and ILPD male=1 and Selector=1. Phase22 diabetes uses UCI 529 grouped by predictors. Exact feature screening cannot prove person separation. PneumoniaMNIST lacks subject keys. CheXpert groups 234 images in 200 studies by patient. Only training metadata was available. Release ECG has five SCP outputs, research ECG is binary. Phase25 sepsis uses the [challenge labels](https://moody-challenge.physionet.org/2019/) and patient groups across both sites. Stroke is historical status. Survey estimates are unweighted. Previously examined benchmarks are exposed for candidate selection. New cohort comparisons are limited to the two experiments described in the improvement report.

# Missing evidence

Inspected release bundles, train_all_diseases.py, train_multimodal.py, medication_ml.py, ECG loaders, local subject files, split manifests and saved research cohorts. [Matched MIMIC ECG](https://physionet.org/content/mimic-iv-ecg/1.0/) cannot repair positional fusion or supply this release training manifest. [FAERS](https://www.fda.gov/media/158614/download) reports and [DrugBank interactions](https://dev.drugbank.com/guides/implementation/ddi_checker) lack the matched patient histories, negative controls or follow-up required here. No restricted records accessed. Medication serious misses, abstention and coverage remain unknown.

### 6. release:ecg_model_ptbxl.pt

PTB-XL training IDs and exact preprocessing run absent. The five-class fold 10 probe may overlap training. Recover a verified exclusion manifest or use an external cohort with the same SCP labels. Potentially recoverable through provenance.

### 7. release:fusion_model_gbdt.joblib

train_multimodal truncates unrelated sources by position. No verified same-person, same-time ECG, CXR and tabular keys. Rebuild with linked modalities and locked subjects. Replacement is appropriate if the required evidence cannot be recovered.

### 12. release:medication_adr_model.joblib

Synthetic ADR severity. Spontaneous reports lack adjudicated severity and matched non-events with this history. Obtain graded exposure outcomes. Replacement is appropriate if the required evidence cannot be recovered.

### 13. release:medication_ddi_model.joblib

Synthetic four-level DDI graph risk. Rule labels are circular. Obtain adjudicated co-exposures, severity and contraindications for serious miss counts. Replacement is appropriate if the required evidence cannot be recovered.

### 14. release:medication_outcome_model.joblib

Synthetic response categories without follow-up definition. Obtain linked treatment changes and timed adjudicated outcomes. Replacement is appropriate if the required evidence cannot be recovered.

### 15. release:pneumonia_model.joblib

Synthetic symptoms and labs. PneumoniaMNIST and CheXpert lack the ten tabular inputs. Obtain paired presentation data and adjudication. Replacement is appropriate if the required evidence cannot be recovered.

### 17. release:sepsis_model.joblib

Synthetic static label without onset, window or horizon. PhysioNet lacks required history fields. Define a timed endpoint and retrain on grouped stays. Replacement is appropriate if the required evidence cannot be recovered.

### 18. release:stroke_model.joblib

Synthetic score without dated incident or historical status endpoint. NHANES prior stroke lacks matching predictors and timing. Define outcome and retrain. Replacement is appropriate if the required evidence cannot be recovered.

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
