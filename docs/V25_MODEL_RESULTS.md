# Original models at V2.5

Fresh identity checks. Classification and [benchmark metrics](V21_MODEL_RESULTS.md) carried forward. No external test outcomes. Precision planning shows positive and negative counts respectively. [Full matrix](../ai/evaluation/v25/matrix.json).

ID | Model | Technical | Numerical | Independent | Minimum planning counts | Evidence gap
---|---|---|---|---|---|---
1 | release:ckd_model.joblib | PASS | FAIL | FAIL | - | External CKD panel
2 | release:ckd_public.joblib | PASS | PASS | BLOCKED | 139 / 246 | Obtain kidney subject keys
3 | release:cxr_model_chexpert.pt | PASS | FAIL | FAIL | - | Secure labeled training images
4 | release:diabetes_model.joblib | PASS | FAIL | FAIL | - | Separate Pima panel
5 | release:diabetes_public.joblib | PASS | PASS | BLOCKED | 289 / 350 | Obtain Pima subject keys
6 | release:ecg_model_ptbxl.pt | PASS | BLOCKED | BLOCKED | - | Recover five-label training IDs
7 | release:fusion_model_gbdt.joblib | PASS | BLOCKED | BLOCKED | - | Link same encounter
8 | release:heart_disease_benchmark.joblib | PASS | PASS | BLOCKED | 289 / 323 | Link Cleveland and Hungary patients
9 | release:heart_disease_model.joblib | PASS | FAIL | FAIL | - | New keyed cardiac site
10 | release:liver_disease_model.joblib | PASS | FAIL | FAIL | - | Verify ILPD labs and targets
11 | release:liver_disease_public.joblib | PASS | FAIL | FAIL | - | Improve recall on development data
12 | release:medication_adr_model.joblib | BLOCKED | BLOCKED | BLOCKED | - | Adjudicate exposures and controls
13 | release:medication_ddi_model.joblib | BLOCKED | BLOCKED | BLOCKED | - | Grade co-exposures
14 | release:medication_outcome_model.joblib | BLOCKED | BLOCKED | BLOCKED | - | Link treatment and follow-up
15 | release:pneumonia_model.joblib | PASS | BLOCKED | BLOCKED | - | Collect ten presentation fields
16 | release:pneumonia_public.joblib | PASS | PASS | BLOCKED | 139 / 350 | Recover image subject keys
17 | release:sepsis_model.joblib | PASS | BLOCKED | BLOCKED | - | Adjudicate onset and risk sets
18 | release:stroke_model.joblib | PASS | BLOCKED | BLOCKED | - | Follow stroke-free cohort
19 | release:tabular_model_hgb.joblib | PASS | FAIL | FAIL | - | Refit without full-data imputation
20 | research-v15:sepsis | PASS | FAIL | FAIL | - | Reduce missed events and alarms
21 | research-v15:stroke | PASS | FAIL | FAIL | - | Reduce historical false positives
22 | research:phase22-ckd-extratrees | PASS | PASS | BLOCKED | 139 / 246 | Obtain kidney subject keys
23 | research:phase22-diabetes-529-extratrees | PASS | FAIL | FAIL | - | Verify repeated profiles
24 | research:phase22-ilpd-extratrees | PASS | PASS | BLOCKED | 289 / 350 | Obtain ILPD keys
25 | research:phase22-pneumoniamnist-cxr | PASS | FAIL | FAIL | - | Independent radiograph panel
26 | research:phase22-ptbxl-ecg | PASS | FAIL | FAIL | - | Validate noise and misses
27 | research:sepsis_research_v1 | PASS | FAIL | FAIL | - | Reduce hourly false alarms
28 | research:stroke_status_research_v1 | PASS | FAIL | FAIL | - | Reduce missed historical cases
