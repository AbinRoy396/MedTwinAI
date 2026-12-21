# V3.2 model viability

A retains a numerical pass only. B requires performance work. C requires retraining. D needs data reconstruction. E needs endpoint reconstruction. F excludes the contaminated legacy fit. All remain outside clinical use.

ID | Artifact | Route | Endpoint | Next evidence
--- | --- | --- | --- | ---
1 | release:ckd_model.joblib | C | ckd | External CKD panel
2 | release:ckd_public.joblib | A | ckd | Obtain kidney subject keys
3 | release:cxr_model_chexpert.pt | D | chest X-ray | Secure labeled training images
4 | release:diabetes_model.joblib | C | diabetes | Separate Pima panel
5 | release:diabetes_public.joblib | A | diabetes | Obtain Pima subject keys
6 | release:ecg_model_ptbxl.pt | D | five-output ECG | Recover five-label training IDs
7 | release:fusion_model_gbdt.joblib | D | multimodal fusion | Link same encounter
8 | release:heart_disease_benchmark.joblib | A | heart disease | Link Cleveland and Hungary patients
9 | release:heart_disease_model.joblib | C | heart disease | New keyed cardiac site
10 | release:liver_disease_model.joblib | C | liver disease | Verify ILPD labs and targets
11 | release:liver_disease_public.joblib | B | liver disease | Improve recall on development data
12 | release:medication_adr_model.joblib | E | medication ADR | Adjudicate exposures and controls
13 | release:medication_ddi_model.joblib | E | medication DDI | Grade co-exposures
14 | release:medication_outcome_model.joblib | E | medication outcome | Link treatment and follow-up
15 | release:pneumonia_model.joblib | D | pneumonia | Collect ten presentation fields
16 | release:pneumonia_public.joblib | A | pneumonia | Recover image subject keys
17 | release:sepsis_model.joblib | E | sepsis | Adjudicate onset and risk sets
18 | release:stroke_model.joblib | E | stroke | Follow stroke-free cohort
19 | release:tabular_model_hgb.joblib | F | Cleveland heart classification | Refit without full-data imputation
20 | research-v15:sepsis | B | sepsis next-12-hour event classification | Reduce missed events and alarms
21 | research-v15:stroke | B | cross-sectional historical stroke status | Reduce historical false positives
22 | research:phase22-ckd-extratrees | A | ckd | Obtain kidney subject keys
23 | research:phase22-diabetes-529-extratrees | B | diabetes_529 | Verify repeated profiles
24 | research:phase22-ilpd-extratrees | A | liver | Obtain ILPD keys
25 | research:phase22-pneumoniamnist-cxr | B | pneumonia image | Independent radiograph panel
26 | research:phase22-ptbxl-ecg | B | binary ECG abnormality | Validate noise and misses
27 | research:sepsis_research_v1 | B | hourly_sepsis_label_classification | Reduce hourly false alarms
28 | research:stroke_status_research_v1 | B | prior_stroke_status_classification | Reduce missed historical cases
