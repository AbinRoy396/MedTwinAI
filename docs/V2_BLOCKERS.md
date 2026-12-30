# Endpoint recovery and custodian requests

All eight remain BLOCKED. The [replay](../ai/evaluation/v170/replay.json) retains actual feature and class order. Only 6 has an exploratory probe, with uncertain training overlap. No compatible cohort justified new inference. No revised numerical policy is active.

## Unsent request template

Please provide the following model-specific material under an approved research agreement. Include purpose and retention terms, release identifier, checksum, site, dictionary, measurement units, adjudication procedures, cohort selection, missingness, sampling frame, timestamps of feature availability, exclusion attestations for training and prior studies, stable pseudonymous patient and encounter linkage, and study linkage where relevant. Keep reidentification keys at the custodian. Supply no direct identifiers. Confirm lawful access and institutional approval before transfer.

ID | Required supplement | Why existing material fails
---|---|---
6 | Training manifest, exact transform, lead order, 100 Hz ten-second signal contract, independent NORM, MI, STTC, CD and HYP reference labels | Binary PTB-XL results and [Chapman rhythm labels](https://physionet.org/content/ecg-arrhythmia/1.0.0/) cannot validate all five outputs.
7 | Joint ECG, chest imaging and structured observations within a prespecified encounter window, missing-modality mask and adjudicated endpoint | Positional truncation creates unrelated pairs. Establish a new linked development set before assessing a fusion claim.
12 | Exposure, dose, denominator, controls, comparable observation, event times and adjudicated severity | Spontaneous reports lack the necessary denominator.
13 | Time-overlapping drug pair exposures, negative pairs, clinical context and independently graded severity | Graph rules reproduce training assumptions.
14 | Treatment start, dose, baseline status, response window, longitudinal follow-up, death and censoring | Synthetic response categories provide no observed follow-up.
15 | Age, fever, cough, dyspnea, saturation, chest pain, smoking, immunocompromise, WBC and CRP at presentation plus reviewed pneumonia diagnosis | Image-only NIH, RSNA or MedMNIST panels lack the presentation contract.
17 | Time-stamped observations, event-free baseline, clinical onset definition, prediction window and complete follow-up | Static labels do not identify a horizon. Review the proposed six-hour design before extraction.
18 | Stroke-free index, prior predictors, dated incident stroke, follow-up, death and censoring | NHANES measures prior history. Review a one-year horizon before extraction.

## Permissions and preflight

For [eICU 2.0](https://physionet.org/content/eicu-crd/2.0/), [MIMIC-IV](https://physionet.org/content/mimiciv/3.1/) or [MIMIC-CXR](https://physionet.org/content/mimic-cxr/2.1.0/) register individually, request credentialing with identity, affiliation and reference, complete required CITI Data or Specimens Only Research training, submit proof and sign each project agreement. Verify release-specific [access requirements](https://physionet.org/about/faqs/) and local permissions. These are leads for 7, 12 through 15 and 17. Availability of endpoint adjudication or fully aligned inputs remains unverified. Request [CheXpert](https://stanfordmlgroup.github.io/competitions/chexpert/) training data from Stanford AIMI under authorized institutional terms. No requests sent.

Use scripts.v2_data.review_manifest with the model ID, private parsed manifest and prior exclusion rows. Each document field in required_documents references a local protocol or source dictionary. The intake checks schema identity and rejects cross-set overlap or missing mandatory key evidence. It always leaves confirmation unauthorized. It cannot substitute for row-level endpoint loaders, time-window validation, adjudication or review of ambiguous identities. Implement those after receiving actual source schemas.

For 7 and 12 through 14 no numerical policy exists. Proposed review only. For 7 prespecify sensitivity and specificity constraints and paired incremental benefit over the strongest individual modality. For medication tasks require classwise sensitivity and precision, macro F1, calibration and explicit severe-case miss limits. Obtain clinical and statistical agreement on numerical margins, sample size and multiplicity before viewing outcomes. Preserve existing floors elsewhere.
