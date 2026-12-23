# V5 original model evidence

[Registry and hashes](../ai/evaluation/v5/model_registry.json). [New experiments](V5_MODEL_COMPARISONS.md). No fresh independent inference. All original decisions retained from V3.3. The separate mortality study has no original model counterpart. No candidate met replacement gates.

Accuracy / sensitivity / specificity / AUROC / AP / Brier. A dash marks unavailable evidence. Related studies are development only. No eligible winner. Historical tuples use [stored original results](../ai/evaluation/v31/audit.json). See [site and survey breakdown](V32_MODEL_RESULTS.md) for additional adverse results including model 19. Models 3 and 6 have exploratory averages only. Selective ECG omits 188 subjects. Comparisons across cohorts are descriptive.

ID | Original | Algorithm | Historical | Related study | Technical | Numerical | Independent | Route | Limitation | Next
--- | --- | --- | --- | --- | --- | --- | --- | --- | --- | ---
1 | release:ckd_model.joblib | HistGradientBoostingClassifier | 0.620 / 0.992 / 0.000 / 0.327 / 0.511 / 0.287 | 0.777 / 0.807 / 0.726 / 0.873 / 0.942 / 0.136 | PASS | FAIL | FAIL | D | Generated renal training. Historical specificity zero | External CKD panel
2 | release:ckd_public.joblib | Pipeline | 0.990 / 0.984 / 1.000 / 1.000 / 1.000 / 0.009 | — | PASS | PASS | BLOCKED | A | UCI holdout lacks external subject reconciliation | Obtain kidney subject keys
3 | release:cxr_model_chexpert.pt | chest X-ray | 0.572 / 0.429 / 0.571 / 0.476 / 0.203 / 0.270 | — | PASS | FAIL | FAIL | C | CheXpert multi-label endpoint. Border experiment addresses another task | Secure labeled training images
4 | release:diabetes_model.joblib | HistGradientBoostingClassifier | 0.349 / 1.000 / 0.000 / 0.536 / 0.337 / 0.549 | 0.771 / 0.572 / 0.877 / 0.833 / 0.708 / 0.157 | PASS | FAIL | FAIL | D | Generated development differs from the public benchmark | Separate Pima panel
5 | release:diabetes_public.joblib | Pipeline | 0.719 / 0.776 / 0.688 / 0.824 / 0.696 / 0.170 | — | PASS | PASS | BLOCKED | A | Pima cohort already exposed | Obtain Pima subject keys
6 | release:ecg_model_ptbxl.pt | ECG | 0.829 / 0.553 / 0.883 / 0.850 / 0.675 / 0.122 | — | PASS | BLOCKED | BLOCKED | C | Five-label roster missing. Rhythm codes cannot supply negatives | Recover five-label training IDs
7 | release:fusion_model_gbdt.joblib | HistGradientBoostingClassifier | — / — / — / — / — / — | — | PASS | BLOCKED | BLOCKED | D | Missing paired modalities, timing and outcome | Link same encounter
8 | release:heart_disease_benchmark.joblib | Pipeline | 0.802 / 0.762 / 0.824 / 0.835 / 0.712 / 0.153 | — | PASS | PASS | BLOCKED | A | Cross-site linkage remains unresolved | Link Cleveland and Hungary patients
9 | release:heart_disease_model.joblib | HistGradientBoostingClassifier | 0.934 / 0.929 / 0.939 / 0.992 / 0.991 / 0.036 | Four sites below | PASS | FAIL | FAIL | B | Clinical coding and cohort shift require site checks | New keyed cardiac site
10 | release:liver_disease_model.joblib | HistGradientBoostingClassifier | 0.286 / 0.000 / 1.000 / 0.612 / 0.772 / 0.367 | 0.715 / 0.912 / 0.242 / 0.729 / 0.873 / 0.182 | PASS | FAIL | FAIL | D | Generated liver training with uncertain lab equivalence | Verify ILPD labs and targets
11 | release:liver_disease_public.joblib | Pipeline | 0.671 / 0.578 / 0.902 / 0.752 / 0.907 / 0.173 | — | PASS | FAIL | FAIL | B | Historical recall shortfall. New operating point also loses sensitivity | Improve recall on development data
12 | release:medication_adr_model.joblib | RandomForestClassifier | — / — / — / — / — / — | — | BLOCKED | BLOCKED | BLOCKED | E | Display order differs from fitted classes and ADR outcomes lack adjudication | Adjudicate exposures and controls
13 | release:medication_ddi_model.joblib | RandomForestClassifier | — / — / — / — / — / — | — | BLOCKED | BLOCKED | BLOCKED | E | Minor interaction class absent from fitted classes | Grade co-exposures
14 | release:medication_outcome_model.joblib | RandomForestClassifier | — / — / — / — / — / — | — | BLOCKED | BLOCKED | BLOCKED | E | Class mapping requires adapter and treatment follow-up unavailable | Link treatment and follow-up
15 | release:pneumonia_model.joblib | HistGradientBoostingClassifier | — / — / — / — / — / — | — | PASS | BLOCKED | BLOCKED | D | No matched presentation fields and outcome at prediction time | Collect ten presentation fields
16 | release:pneumonia_public.joblib | LogisticRegression | 0.873 / 0.974 / 0.705 / 0.924 / 0.923 / 0.123 | — | PASS | PASS | BLOCKED | A | Pediatric benchmark reused. No independently resolved subjects | Recover image subject keys
17 | release:sepsis_model.joblib | HistGradientBoostingClassifier | — / — / — / — / — / — | — | PASS | BLOCKED | BLOCKED | E | Release endpoint lacks onset timing and compatible longitudinal fields | Adjudicate onset and risk sets
18 | release:stroke_model.joblib | HistGradientBoostingClassifier | — / — / — / — / — / — | — | PASS | BLOCKED | BLOCKED | E | Prospective index and incident stroke unavailable | Follow stroke-free cohort
19 | release:tabular_model_hgb.joblib | HistGradientBoostingClassifier | 0.902 / 0.929 / 0.879 / 0.963 / 0.963 / 0.077 | — | PASS | FAIL | FAIL | F | Legacy preprocessing contamination unresolved for the original | Refit without full-data imputation
20 | research-v15:sepsis | median, missing flags, standardization, logistic | 0.816 / 0.429 / 0.819 / 0.719 / 0.014 / 0.005 | — | PASS | FAIL | FAIL | B | Historical false alerts and missed positive stays | Reduce missed events and alarms
21 | research-v15:stroke | median, missing flags, standardization, logistic | 0.624 / 0.783 / 0.617 / 0.751 / 0.098 / 0.039 | 0.661 / 0.790 / 0.656 / 0.780 / 0.094 / 0.199 | PASS | FAIL | FAIL | B | Many false alarms at the shipped low cutoff | Reduce historical false positives
22 | research:phase22-ckd-extratrees | Pipeline | 0.970 / 0.952 / 1.000 / 1.000 / 1.000 / 0.020 | — | PASS | PASS | BLOCKED | A | Grouped development score lacks external keys | Obtain kidney subject keys
23 | research:phase22-diabetes-529-extratrees | Pipeline | 0.829 / 0.955 / 0.605 / 0.958 / 0.980 / 0.081 | — | PASS | FAIL | FAIL | C | Repeated symptom profiles require subject reconciliation | Verify repeated profiles
24 | research:phase22-ilpd-extratrees | Pipeline | 0.762 / 0.804 / 0.659 / 0.781 / 0.898 / 0.187 | — | PASS | PASS | BLOCKED | A | ILPD subject separation uncertain | Obtain ILPD keys
25 | research:phase22-pneumoniamnist-cxr | cxr | 0.835 / 0.966 / 0.645 / 0.915 / 0.904 / 0.130 | Restoration 0.898 / 0.873 / 0.978 / 0.986 / 0.996 / 0.073 | PASS | FAIL | FAIL | B | Border changes expose sensitivity in a separate image comparator | Independent radiograph panel
26 | research:phase22-ptbxl-ecg | ecg | 0.708 / 0.583 / 0.833 / 0.781 / 0.783 / 0.227 | Selective reference 0.880 / 0.872 / 0.887 / 0.928 / 0.918 / 0.100 | PASS | FAIL | FAIL | B | Device shift and noise sensitivity unresolved | Validate noise and misses
27 | research:sepsis_research_v1 | Pipeline | 0.848 / 0.364 / 0.854 / 0.638 / 0.046 / 0.214 | Separate GRU policy only | PASS | FAIL | FAIL | B | Hourly false alerts and missing adjudicated onset | Reduce hourly false alarms
28 | research:stroke_status_research_v1 | Pipeline | 0.848 / 0.360 / 0.864 / 0.816 / 0.104 / 0.192 | — | PASS | FAIL | FAIL | B | Low sensitivity on later prior-status survey | Reduce missed historical cases

See [card details](V4_MODEL_CARDS.md) and [site results](V33_MODEL_RESULTS.md).
