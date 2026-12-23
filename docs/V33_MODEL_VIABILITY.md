# V3.3 model viability

Prioritize B targeted studies, A independent linkage, C improved data, D reconstruction and E corrected endpoints. F excludes current use. Counts are historical benchmark units, not verified unique patients or training sizes. Unknown counts remain unresolved. [Feature contracts and hashes](../ai/evaluation/v33/decisions.json) and [development missingness](V32_DATA_QUALITY_AUDIT.md). No clinical use.

ID | Task | Estimator | Training | N / positive / negative | Route | Limitation | Action
--- | --- | --- | --- | --- | --- | --- | ---
1 | ckd | HistGradientBoostingClassifier | generated renal | 400 / 250 / 150 | D | Generated renal training. Historical specificity zero | External CKD panel
2 | ckd | Pipeline | UCI336 | 100 / 62 / 38 | A | UCI holdout lacks external subject reconciliation | Obtain kidney subject keys
3 | chest X-ray | chest X-ray | CheXpert dev stub, training unknown | 234 / ? / ? | C | CheXpert multi-label endpoint. Border experiment addresses another task | Secure labeled training images
4 | diabetes | HistGradientBoostingClassifier | generated diabetes | 768 / 268 / 500 | D | Generated development differs from the public benchmark | Separate Pima panel
5 | diabetes | Pipeline | OpenML37 | 192 / 67 / 125 | A | Pima cohort already exposed | Obtain Pima subject keys
6 | five-output ECG | ECG | PTB-XL, exclusion list absent | 48 / ? / ? | C | Five-label roster missing. Rhythm codes cannot supply negatives | Recover five-label training IDs
7 | multimodal fusion | HistGradientBoostingClassifier | positional fusion | ? / ? / ? | D | Missing paired modalities, timing and outcome | Link same encounter
8 | heart disease | Pipeline | UCI45 Cleveland | 293 / 105 / 188 | A | Cross-site linkage remains unresolved | Link Cleveland and Hungary patients
9 | heart disease | HistGradientBoostingClassifier | Cleveland derivative | 122 / 56 / 66 | B | Clinical coding and cohort shift require site checks | New keyed cardiac site
10 | liver disease | HistGradientBoostingClassifier | generated liver | 583 / 416 / 167 | D | Generated liver training with uncertain lab equivalence | Verify ILPD labs and targets
11 | liver disease | Pipeline | ILPD | 143 / 102 / 41 | B | Historical recall shortfall. New operating point also loses sensitivity | Improve recall on development data
12 | medication ADR | RandomForestClassifier | synthetic ADR | ? / ? / ? | E | Display order differs from fitted classes and ADR outcomes lack adjudication | Adjudicate exposures and controls
13 | medication DDI | RandomForestClassifier | synthetic DDI | ? / ? / ? | E | Minor interaction class absent from fitted classes | Grade co-exposures
14 | medication outcome | RandomForestClassifier | synthetic response | ? / ? / ? | E | Class mapping requires adapter and treatment follow-up unavailable | Link treatment and follow-up
15 | pneumonia | HistGradientBoostingClassifier | synthetic presentation | ? / ? / ? | D | No matched presentation fields and outcome at prediction time | Collect ten presentation fields
16 | pneumonia | LogisticRegression | PneumoniaMNIST | 624 / 390 / 234 | A | Pediatric benchmark reused. No independently resolved subjects | Recover image subject keys
17 | sepsis | HistGradientBoostingClassifier | synthetic sepsis | ? / ? / ? | E | Release endpoint lacks onset timing and compatible longitudinal fields | Adjudicate onset and risk sets
18 | stroke | HistGradientBoostingClassifier | synthetic stroke | ? / ? / ? | E | Prospective index and incident stroke unavailable | Follow stroke-free cohort
19 | Cleveland heart classification | HistGradientBoostingClassifier | Cleveland derivative | 61 / 28 / 33 | F | Legacy preprocessing contamination unresolved for the original | Refit without full-data imputation
20 | sepsis next-12-hour event classification | median, missing flags, standardization, logistic | PhysioNet 2019 | 1313 / 7 / 1306 | B | Historical false alerts and missed positive stays | Reduce missed events and alarms
21 | cross-sectional historical stroke status | median, missing flags, standardization, logistic | NHANES 2015-16 | 1109 / 46 / 1063 | B | Many false alarms at the shipped low cutoff | Reduce historical false positives
22 | ckd | Pipeline | UCI336 | 100 / 62 / 38 | A | Grouped development score lacks external keys | Obtain kidney subject keys
23 | diabetes_529 | Pipeline | UCI529 | 105 / 67 / 38 | C | Repeated symptom profiles require subject reconciliation | Verify repeated profiles
24 | liver | Pipeline | ILPD | 143 / 102 / 41 | A | ILPD subject separation uncertain | Obtain ILPD keys
25 | pneumonia image | cxr | PneumoniaMNIST | 449 / 266 / 183 | B | Border changes expose sensitivity in a separate image comparator | Independent radiograph panel
26 | binary ECG abnormality | ecg | PTB-XL | 48 / 24 / 24 | B | Device shift and noise sensitivity unresolved | Validate noise and misses
27 | hourly_sepsis_label_classification | Pipeline | PhysioNet 2019 | 12615 / 140 / 12475 | B | Hourly false alerts and missing adjudicated onset | Reduce hourly false alarms
28 | prior_stroke_status_classification | Pipeline | NHANES 2017-18 | 785 / 25 / 760 | B | Low sensitivity on later prior-status survey | Reduce missed historical cases
