# V2 model status

Table A supplements [full original metrics](V170_ORIGINALS.md) and [intervals](../ai/evaluation/v170/statistics.json). Technical PASS requires a verified hash and recorded loaded inference with prior decision replay. Six has only a probe. Remaining technical blocks passed load checks only. Performance combines the prior panels under unchanged rules. Independent FAIL indicates a demonstrated disqualifying performance failure, without implying that an independent cohort was available. No new external cohorts.

ID | Original | Technical | Performance | Independent | Next evidence
---|---|---|---|---|---
1 | release:ckd_model.joblib | PASS | FAIL | FAIL | External CKD panel
2 | release:ckd_public.joblib | PASS | PASS | BLOCKED | Obtain kidney subject keys
3 | release:cxr_model_chexpert.pt | PASS | FAIL | FAIL | Secure labeled training images
4 | release:diabetes_model.joblib | PASS | FAIL | FAIL | Separate Pima panel
5 | release:diabetes_public.joblib | PASS | PASS | BLOCKED | Obtain Pima subject keys
6 | release:ecg_model_ptbxl.pt | PASS | BLOCKED | BLOCKED | Recover five-label training IDs
7 | release:fusion_model_gbdt.joblib | BLOCKED | BLOCKED | BLOCKED | Link same encounter
8 | release:heart_disease_benchmark.joblib | PASS | PASS | BLOCKED | Link Cleveland and Hungary patients
9 | release:heart_disease_model.joblib | PASS | FAIL | FAIL | New keyed cardiac site
10 | release:liver_disease_model.joblib | PASS | FAIL | FAIL | Verify ILPD labs and targets
11 | release:liver_disease_public.joblib | PASS | FAIL | FAIL | Improve recall on development data
12 | release:medication_adr_model.joblib | BLOCKED | BLOCKED | BLOCKED | Adjudicate exposures and controls
13 | release:medication_ddi_model.joblib | BLOCKED | BLOCKED | BLOCKED | Grade co-exposures
14 | release:medication_outcome_model.joblib | BLOCKED | BLOCKED | BLOCKED | Link treatment and follow-up
15 | release:pneumonia_model.joblib | BLOCKED | BLOCKED | BLOCKED | Collect ten presentation fields
16 | release:pneumonia_public.joblib | PASS | PASS | BLOCKED | Recover image subject keys
17 | release:sepsis_model.joblib | BLOCKED | BLOCKED | BLOCKED | Adjudicate onset and risk sets
18 | release:stroke_model.joblib | BLOCKED | BLOCKED | BLOCKED | Follow stroke-free cohort
19 | release:tabular_model_hgb.joblib | PASS | FAIL | FAIL | Refit without full-data imputation
20 | research-v15:sepsis | PASS | FAIL | FAIL | Reduce missed events and alarms
21 | research-v15:stroke | PASS | FAIL | FAIL | Reduce historical false positives
22 | research:phase22-ckd-extratrees | PASS | PASS | BLOCKED | Obtain kidney subject keys
23 | research:phase22-diabetes-529-extratrees | PASS | FAIL | FAIL | Verify repeated profiles
24 | research:phase22-ilpd-extratrees | PASS | PASS | BLOCKED | Obtain ILPD keys
25 | research:phase22-pneumoniamnist-cxr | PASS | FAIL | FAIL | Independent radiograph panel
26 | research:phase22-ptbxl-ecg | PASS | FAIL | FAIL | Validate noise and misses
27 | research:sepsis_research_v1 | PASS | FAIL | FAIL | Reduce hourly false alarms
28 | research:stroke_status_research_v1 | PASS | FAIL | FAIL | Reduce missed historical cases

## Table B

See [nine operating rules and challengers](V170_CHALLENGERS.md) and [development controls](V2_STUDIES.md). No new acceptance.

## Table C

Task | Original IDs | Validated originals | Validated replacements | Missing evidence
---|---|---|---|---
Cleveland heart classification | 19 | 0 | 0 | Refit without full-data imputation
binary ECG abnormality | 26 | 0 | 0 | Validate noise and misses
chest X-ray | 3 | 0 | 0 | Secure labeled training images
ckd | 1, 2, 22 | 0 | 0 | External CKD panel, Obtain kidney subject keys, Obtain kidney subject keys
cross-sectional historical stroke status | 21 | 0 | 0 | Reduce historical false positives
diabetes | 4, 5 | 0 | 0 | Separate Pima panel, Obtain Pima subject keys
diabetes_529 | 23 | 0 | 0 | Verify repeated profiles
five-output ECG | 6 | 0 | 0 | Recover five-label training IDs
heart disease | 8, 9 | 0 | 0 | Link Cleveland and Hungary patients, New keyed cardiac site
hourly_sepsis_label_classification | 27 | 0 | 0 | Reduce hourly false alarms
liver | 24 | 0 | 0 | Obtain ILPD keys
liver disease | 10, 11 | 0 | 0 | Verify ILPD labs and targets, Improve recall on development data
medication ADR | 12 | 0 | 0 | Adjudicate exposures and controls
medication DDI | 13 | 0 | 0 | Grade co-exposures
medication outcome | 14 | 0 | 0 | Link treatment and follow-up
multimodal fusion | 7 | 0 | 0 | Link same encounter
pneumonia | 15, 16 | 0 | 0 | Collect ten presentation fields, Recover image subject keys
pneumonia image | 25 | 0 | 0 | Independent radiograph panel
prior_stroke_status_classification | 28 | 0 | 0 | Reduce missed historical cases
sepsis | 17 | 0 | 0 | Adjudicate onset and risk sets
sepsis next-12-hour event classification | 20 | 0 | 0 | Reduce missed events and alarms
stroke | 18 | 0 | 0 | Follow stroke-free cohort
