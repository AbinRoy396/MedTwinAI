# MedTwinAI v1.7.0 — independent validation execution gates

Status: **research planning and evidence controls only**. This document does not establish any new model PASS, dataset acquisition, or clinical approval.

## Baseline (v1.6.9, commit 43f45bf)

- 28 originals: 0 PASS, 14 FAIL, 14 BLOCKED.
- 20 original benchmark panels with usable evidence; six with within-source subject separation.
- One binary ECG replacement has PTB-XL-only research acceptance. The frozen model **did not** satisfy external CPSC sensitivity, specificity, or AUROC gates. Clinical diagnosis remains disabled.
- Acceptance thresholds are defined in `scripts/v167_policy.py`. Do not change them to improve pass counts.

## Immediate execution order

### 1. Recover identity evidence for six numerical qualifiers

| Original | Identity or compatibility evidence needed | Acceptance action |
|---|---|---|
| 2 public CKD | Training/test patient-key partition manifest or new independent 24-feature renal cohort | Verify patient disjointness, freeze artifact, score independently |
| 5 public diabetes | Original Pima subject identifiers or new independent eight-input compatible patients | Verify units and subject disjointness before inference |
| 8 heart benchmark | Patient linkage across source sites, plus seven-feature independent angiography cohort | Exclude known repeated profile; verify cross-site linkage |
| 16 public pneumonia | Image-to-study-to-patient mapping, including duplicate-image adjudication | Resolve 8 train/validation and 3 test repeated images; independently confirm |
| 22 phase22 CKD | Training/test patient keys or new keyed compatible CKD cohort | Verify split independence and source exposure |
| 24 phase22 ILPD | Patient-linked ILPD-compatible labs and adjudicated liver labels | Confirm direct bilirubin and A/G ratio feature definitions |

Different filenames, row indices, or non-identical features do not prove different patients. If provenance cannot be recovered, keep BLOCKED.

### 2. Obtain eight endpoint-specific datasets

Use `docs/V169_INDEPENDENT_EVIDENCE.md` for detailed contracts and approved acquisition routes. Do not replace missing outcomes with proxies.

| Original | Minimum missing evidence |
|---|---|
| 6 five-label ECG | Training provenance, NORM/MI/STTC/CD/HYP labels, compatible external recordings |
| 7 fusion | Encounter-linked multimodal inputs and adjudicated outcome |
| 12 medication ADR | Exposure denominator, controls, timed adjudicated events |
| 13 medication DDI | Independently graded interaction severity and co-exposure intervals |
| 14 medication outcome | Treatment start, timed response, follow-up and censoring |
| 15 pneumonia | Ten matched presentation predictors and adjudicated outcome |
| 17 sepsis | Onset, observation windows, horizon and timestamped features |
| 18 stroke | Stroke-free index, incident events, follow-up and censoring |

**Owner-dependent action:** obtain research credentialing, dataset agreements and clinical data-steward approval where required. Never upload patient-identifying crosswalks to GitHub.

### 3. Investigate numerical failures without test reuse

Keep the 14 original FAIL decisions unchanged until *their own* frozen original artifacts pass the pre-existing task-specific policy on eligible evidence. Train replacement candidates separately using development-only data. Record original and candidate hashes, dataset exposure, thresholds and evaluation outcomes separately.

### 4. ECG transfer failure investigation

Use the previously exposed CPSC cohort for **diagnostics only**: label ontology differences, lead and sample-rate compatibility, site/device shift, calibration, subgroup error and quality-screen coverage. A tuned candidate must be frozen before testing on a new untouched, label-compatible, patient-independent cohort. Report both full-cohort and retained-recording metrics. Do not promote the current candidate to external acceptance.

## Evidence checklist required before a PASS

1. Exact task, index time, endpoint and prediction horizon.
2. Artifact hash and frozen preprocessing/threshold.
3. Authorized source, version, inclusion/exclusion criteria, patient and encounter counts.
4. Patient-level train/development/test exclusion, duplicate and overlap checks, and cohort exposure history.
5. Independently verified outcome labels and input compatibility.
6. Sensitivity, specificity, AUROC, AUPRC relative to prevalence, confusion matrix, calibration and confidence intervals.
7. Existing task-specific gates passed on all required panels.
8. Reproducible execution and documented reviewer decision.

When any required item is missing, preserve FAIL or BLOCKED according to the existing policy. No development CV or already inspected cohort can substitute for untouched confirmation.

## Release restrictions

No original model overwrite; no silent status promotion; no merge, clinical release, deployment, or automated diagnosis. Engineering CI passing is not clinical validation.

## Next measurable milestone

Acquire at least one **authorized, patient-keyed, task-compatible cohort** not used for model development or prior testing; execute a frozen original or replacement evaluation and publish its full provenance. If access is unavailable, publish the exact access request and maintain existing statuses.

## First cohort request for the renal data steward

Please confirm whether your institution can authorize offline research evaluation of frozen CKD originals 2 and 22 on an independent cohort. Before sharing data, provide the permitted uses, review and agreement requirements, source version, collection dates, inclusion criteria, index visit definition, reference diagnosis and adjudication method. Please supply a data dictionary mapping all 24 UCI 336 predictors, including units, category coding, missing values and availability at the index visit. Identify any predictors used in assigning the reference diagnosis.

Please arrange secure local linkage against the training, development and previously scored populations for both models. Document the linkage method, unresolved matches, duplicate encounters, exclusions and remaining patient and outcome counts. Keep identifiers and crosswalks inside the approved environment. If linkage is impossible, describe the limits before scoring. Do not send patient records through GitHub.

Keep outcomes sealed until eligibility, sample size, artifact hashes, preprocessing, thresholds and analysis plan are frozen. Report each original separately. A recovered split manifest can clarify past exposure but cannot make a scored panel untouched.

## Rechecking the archive

Run `python -m scripts.v170_evidence_gate` and `python -m scripts.v170_dataset_exposure` from the repository root. The gate rebuilds the decisions from archived evidence using the existing policy and checks the split manifests against v1.6.8. The registry covers 27 panel entries across 20 originals and 19 dataset names. Names can alias the same source. Absence from the registry provides no evidence of independence. Neither command loads weights or evaluates new patients.
