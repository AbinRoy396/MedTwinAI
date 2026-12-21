# V3.1 model forensic audit

[Machine-readable audit](../ai/evaluation/v31/audit.json) preserves source, features, fitted labels where recorded, preprocessing, operating points and SHA-256. [Original benchmarks](V31_MODEL_RESULTS.md) remain separated from development candidates. The 28 freshly repeated synthetic checks bypass upstream acquisition and do not validate endpoints. Causes below are limitations or hypotheses unless a measured defect is stated.

ID | Source | Target | Main concern
---|---|---|---
1 | generated renal | ckd | Generated renal training. Historical specificity zero
2 | UCI336 | ckd | UCI holdout lacks external subject reconciliation
3 | CheXpert dev stub, training unknown | chest X-ray | CheXpert multi-label endpoint. Border experiment addresses another task
4 | generated diabetes | diabetes | Generated development differs from the public benchmark
5 | OpenML37 | diabetes | Pima cohort already exposed
6 | PTB-XL, exclusion list absent | five-output ECG | Five-label roster missing. Rhythm codes cannot supply negatives
7 | positional fusion | multimodal fusion | Missing paired modalities, timing and outcome
8 | UCI45 Cleveland | heart disease | Cross-site linkage remains unresolved
9 | Cleveland derivative | heart disease | Clinical coding and cohort shift require site checks
10 | generated liver | liver disease | Generated liver training with uncertain lab equivalence
11 | ILPD | liver disease | Historical recall shortfall. New operating point also loses sensitivity
12 | synthetic ADR | medication ADR | Display order differs from fitted classes and ADR outcomes lack adjudication
13 | synthetic DDI | medication DDI | Minor interaction class absent from fitted classes
14 | synthetic response | medication outcome | Class mapping requires adapter and treatment follow-up unavailable
15 | synthetic presentation | pneumonia | No matched presentation fields and outcome at prediction time
16 | PneumoniaMNIST | pneumonia | Pediatric benchmark reused. No independently resolved subjects
17 | synthetic sepsis | sepsis | Release endpoint lacks onset timing and compatible longitudinal fields
18 | synthetic stroke | stroke | Prospective index and incident stroke unavailable
19 | Cleveland derivative | Cleveland heart classification | Legacy preprocessing contamination unresolved for the original
20 | PhysioNet 2019 | sepsis next-12-hour event classification | Historical false alerts and missed positive stays
21 | NHANES 2015-16 | cross-sectional historical stroke status | Many false alarms at the shipped low cutoff
22 | UCI336 | ckd | Grouped development score lacks external keys
23 | UCI529 | diabetes_529 | Repeated symptom profiles require subject reconciliation
24 | ILPD | liver | ILPD subject separation uncertain
25 | PneumoniaMNIST | pneumonia image | Border changes expose sensitivity in a separate image comparator
26 | PTB-XL | binary ECG abnormality | Device shift and noise sensitivity unresolved
27 | PhysioNet 2019 | hourly_sepsis_label_classification | Hourly false alerts and missing adjudicated onset
28 | NHANES 2017-18 | prior_stroke_status_classification | Low sensitivity on later prior-status survey
