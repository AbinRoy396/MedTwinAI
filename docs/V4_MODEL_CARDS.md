# V4.0 model cards

## 1. release:ckd_model.joblib

ckd · HistGradientBoostingClassifier · generated renal

Technical PASS, numerical FAIL, independent FAIL. Generated renal training. Historical specificity zero. Next step — External CKD panel. Research only.

## 2. release:ckd_public.joblib

ckd · Pipeline · UCI336

Technical PASS, numerical PASS, independent BLOCKED. UCI holdout lacks external subject reconciliation. Next step — Obtain kidney subject keys. Research only.

## 3. release:cxr_model_chexpert.pt

chest X-ray · chest X-ray · CheXpert dev stub, training unknown

Technical PASS, numerical FAIL, independent FAIL. CheXpert multi-label endpoint. Border experiment addresses another task. Next step — Secure labeled training images. Research only.

## 4. release:diabetes_model.joblib

diabetes · HistGradientBoostingClassifier · generated diabetes

Technical PASS, numerical FAIL, independent FAIL. Generated development differs from the public benchmark. Next step — Separate Pima panel. Research only.

## 5. release:diabetes_public.joblib

diabetes · Pipeline · OpenML37

Technical PASS, numerical PASS, independent BLOCKED. Pima cohort already exposed. Next step — Obtain Pima subject keys. Research only.

## 6. release:ecg_model_ptbxl.pt

five-output ECG · ECG · PTB-XL, exclusion list absent

Technical PASS, numerical BLOCKED, independent BLOCKED. Five-label roster missing. Rhythm codes cannot supply negatives. Next step — Recover five-label training IDs. Research only.

## 7. release:fusion_model_gbdt.joblib

multimodal fusion · HistGradientBoostingClassifier · positional fusion

Technical PASS, numerical BLOCKED, independent BLOCKED. Missing paired modalities, timing and outcome. Next step — Link same encounter. Research only.

## 8. release:heart_disease_benchmark.joblib

heart disease · Pipeline · UCI45 Cleveland

Technical PASS, numerical PASS, independent BLOCKED. Cross-site linkage remains unresolved. Next step — Link Cleveland and Hungary patients. Research only.

## 9. release:heart_disease_model.joblib

heart disease · HistGradientBoostingClassifier · Cleveland derivative

Technical PASS, numerical FAIL, independent FAIL. Clinical coding and cohort shift require site checks. Next step — New keyed cardiac site. Research only.

## 10. release:liver_disease_model.joblib

liver disease · HistGradientBoostingClassifier · generated liver

Technical PASS, numerical FAIL, independent FAIL. Generated liver training with uncertain lab equivalence. Next step — Verify ILPD labs and targets. Research only.

## 11. release:liver_disease_public.joblib

liver disease · Pipeline · ILPD

Technical PASS, numerical FAIL, independent FAIL. Historical recall shortfall. New operating point also loses sensitivity. Next step — Improve recall on development data. Research only.

## 12. release:medication_adr_model.joblib

medication ADR · RandomForestClassifier · synthetic ADR

Technical BLOCKED, numerical BLOCKED, independent BLOCKED. Display order differs from fitted classes and ADR outcomes lack adjudication. Next step — Adjudicate exposures and controls. Research only.

## 13. release:medication_ddi_model.joblib

medication DDI · RandomForestClassifier · synthetic DDI

Technical BLOCKED, numerical BLOCKED, independent BLOCKED. Minor interaction class absent from fitted classes. Next step — Grade co-exposures. Research only.

## 14. release:medication_outcome_model.joblib

medication outcome · RandomForestClassifier · synthetic response

Technical BLOCKED, numerical BLOCKED, independent BLOCKED. Class mapping requires adapter and treatment follow-up unavailable. Next step — Link treatment and follow-up. Research only.

## 15. release:pneumonia_model.joblib

pneumonia · HistGradientBoostingClassifier · synthetic presentation

Technical PASS, numerical BLOCKED, independent BLOCKED. No matched presentation fields and outcome at prediction time. Next step — Collect ten presentation fields. Research only.

## 16. release:pneumonia_public.joblib

pneumonia · LogisticRegression · PneumoniaMNIST

Technical PASS, numerical PASS, independent BLOCKED. Pediatric benchmark reused. No independently resolved subjects. Next step — Recover image subject keys. Research only.

## 17. release:sepsis_model.joblib

sepsis · HistGradientBoostingClassifier · synthetic sepsis

Technical PASS, numerical BLOCKED, independent BLOCKED. Release endpoint lacks onset timing and compatible longitudinal fields. Next step — Adjudicate onset and risk sets. Research only.

## 18. release:stroke_model.joblib

stroke · HistGradientBoostingClassifier · synthetic stroke

Technical PASS, numerical BLOCKED, independent BLOCKED. Prospective index and incident stroke unavailable. Next step — Follow stroke-free cohort. Research only.

## 19. release:tabular_model_hgb.joblib

Cleveland heart classification · HistGradientBoostingClassifier · Cleveland derivative

Technical PASS, numerical FAIL, independent FAIL. Legacy preprocessing contamination unresolved for the original. Next step — Refit without full-data imputation. Research only.

## 20. research-v15:sepsis

sepsis next-12-hour event classification · median, missing flags, standardization, logistic · PhysioNet 2019

Technical PASS, numerical FAIL, independent FAIL. Historical false alerts and missed positive stays. Next step — Reduce missed events and alarms. Research only.

## 21. research-v15:stroke

cross-sectional historical stroke status · median, missing flags, standardization, logistic · NHANES 2015-16

Technical PASS, numerical FAIL, independent FAIL. Many false alarms at the shipped low cutoff. Next step — Reduce historical false positives. Research only.

## 22. research:phase22-ckd-extratrees

ckd · Pipeline · UCI336

Technical PASS, numerical PASS, independent BLOCKED. Grouped development score lacks external keys. Next step — Obtain kidney subject keys. Research only.

## 23. research:phase22-diabetes-529-extratrees

diabetes_529 · Pipeline · UCI529

Technical PASS, numerical FAIL, independent FAIL. Repeated symptom profiles require subject reconciliation. Next step — Verify repeated profiles. Research only.

## 24. research:phase22-ilpd-extratrees

liver · Pipeline · ILPD

Technical PASS, numerical PASS, independent BLOCKED. ILPD subject separation uncertain. Next step — Obtain ILPD keys. Research only.

## 25. research:phase22-pneumoniamnist-cxr

pneumonia image · cxr · PneumoniaMNIST

Technical PASS, numerical FAIL, independent FAIL. Border changes expose sensitivity in a separate image comparator. Next step — Independent radiograph panel. Research only.

## 26. research:phase22-ptbxl-ecg

binary ECG abnormality · ecg · PTB-XL

Technical PASS, numerical FAIL, independent FAIL. Device shift and noise sensitivity unresolved. Next step — Validate noise and misses. Research only.

## 27. research:sepsis_research_v1

hourly_sepsis_label_classification · Pipeline · PhysioNet 2019

Technical PASS, numerical FAIL, independent FAIL. Hourly false alerts and missing adjudicated onset. Next step — Reduce hourly false alarms. Research only.

## 28. research:stroke_status_research_v1

prior_stroke_status_classification · Pipeline · NHANES 2017-18

Technical PASS, numerical FAIL, independent FAIL. Low sensitivity on later prior-status survey. Next step — Reduce missed historical cases. Research only.
