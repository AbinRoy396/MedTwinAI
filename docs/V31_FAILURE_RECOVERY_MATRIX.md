# V3.1 failure recovery matrix

14 historical numerical failures. A related development trial cannot repair a different endpoint. No replacements accepted. Triples are accuracy, sensitivity and specificity.

ID | Artifact | Finding | Recovery test | Further requirement
---|---|---|---|---
1 | release:ckd_model.joblib | Generated renal training. Historical specificity zero | ckd at .50 0.996 / 1.000 / 0.988<br>Nested 0.991 / 0.986 / 1.000 | External CKD panel
3 | release:cxr_model_chexpert.pt | CheXpert multi-label endpoint. Border experiment addresses another task | No compatible new fit | Secure labeled training images
4 | release:diabetes_model.joblib | Generated development differs from the public benchmark | diabetes at .50 0.778 / 0.552 / 0.899<br>Nested 0.766 / 0.726 / 0.787 | Separate Pima panel
9 | release:heart_disease_model.joblib | Clinical coding and cohort shift require site checks | heart at .50 0.835 / 0.813 / 0.854<br>Nested 0.832 / 0.806 / 0.854 | New keyed cardiac site
10 | release:liver_disease_model.joblib | Generated liver training with uncertain lab equivalence | liver at .50 0.690 / 0.930 / 0.116<br>Nested 0.563 / 0.452 / 0.832 | Verify ILPD labs and targets
11 | release:liver_disease_public.joblib | Historical recall shortfall. New operating point also loses sensitivity | liver at .50 0.690 / 0.930 / 0.116<br>Nested 0.563 / 0.452 / 0.832 | Improve recall on development data
19 | release:tabular_model_hgb.joblib | Legacy preprocessing contamination unresolved for the original | heart at .50 0.835 / 0.813 / 0.854<br>Nested 0.832 / 0.806 / 0.854 | Refit without full-data imputation
20 | research-v15:sepsis | Historical false alerts and missed positive stays | Separate GRU policy. 977 false alerts, 12/15 stays | Reduce missed events and alarms
21 | research-v15:stroke | Many false alarms at the shipped low cutoff | stroke at .50 0.964 / 0.000 / 1.000<br>Nested 0.678 / 0.689 / 0.678 | Reduce historical false positives
23 | research:phase22-diabetes-529-extratrees | Repeated symptom profiles require subject reconciliation | No compatible new fit | Verify repeated profiles
25 | research:phase22-pneumoniamnist-cxr | Border changes expose sensitivity in a separate image comparator | Different image comparator. Clean .936 / .967 / .839 | Independent radiograph panel
26 | research:phase22-ptbxl-ecg | Device shift and noise sensitivity unresolved | Development CNN .833 / .842 / .826 | Validate noise and misses
27 | research:sepsis_research_v1 | Hourly false alerts and missing adjudicated onset | Separate GRU policy. 977 false alerts, 12/15 stays | Reduce hourly false alarms
28 | research:stroke_status_research_v1 | Low sensitivity on later prior-status survey | stroke at .50 0.964 / 0.000 / 1.000<br>Nested 0.678 / 0.689 / 0.678 | Reduce missed historical cases

## Eight numerical blockers

ID | Artifact | Gap | Required evidence
---|---|---|---
6 | release:ecg_model_ptbxl.pt | Five-label roster missing. Rhythm codes cannot supply negatives | Recover five-label training IDs
7 | release:fusion_model_gbdt.joblib | Missing paired modalities, timing and outcome | Link same encounter
12 | release:medication_adr_model.joblib | Display order differs from fitted classes and ADR outcomes lack adjudication | Adjudicate exposures and controls
13 | release:medication_ddi_model.joblib | Minor interaction class absent from fitted classes | Grade co-exposures
14 | release:medication_outcome_model.joblib | Class mapping requires adapter and treatment follow-up unavailable | Link treatment and follow-up
15 | release:pneumonia_model.joblib | No matched presentation fields and outcome at prediction time | Collect ten presentation fields
17 | release:sepsis_model.joblib | Release endpoint lacks onset timing and compatible longitudinal fields | Adjudicate onset and risk sets
18 | release:stroke_model.joblib | Prospective index and incident stroke unavailable | Follow stroke-free cohort
