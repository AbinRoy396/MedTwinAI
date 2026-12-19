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
