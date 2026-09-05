# Model Governance and Release Policy

`ai/models/registry.json` is the authoritative inventory of model artifacts, data provenance, release status, and documentation links. A model may not be presented more strongly than its registry status.

| Status | Meaning | API behaviour |
| --- | --- | --- |
| `candidate_unvalidated` | Uses real data but has not passed leakage audit, nested cross-validation, and independent validation. | Returns an explicit warning and requires clinician review. No diagnostic claim. |
| `synthetic_demo` | Trained or evaluated using synthetic data. | Returns `Demo Result`, trust score `0`, and no clinical-style recommendation. |
| `validated` | Reserved for future independently validated models with approved governance. | Not currently assigned to any artifact. |

## Dataset provenance and real-data controls

Every model artifact in `ai/models/registry.json` must declare:

- source and collection context
- license and release restrictions
- whether the dataset is synthetic, restricted, or approved for institutional reuse
- whether the model requires a credential gate before any real-data training or deployment path can be used
- whether clinician review or additional governance approval is mandatory before use

Real patient data must never be used implicitly. Any real-data training workflow must be gated behind explicit environment flags and institutional approval. The system must refuse to train on a real dataset unless the operator has intentionally enabled the secure-data path.

### Required security gate for real-data training

Medication and any other real-data training path must require all of the following:

- `MEDTWIN_ALLOW_REAL_COHORT=1`
- an approved dataset directory or file path such as `MEDTWIN_MIMIC_PATH` or `MEDTWIN_REAL_COHORT_PATH`
- secure storage and institutional access controls
- a documented dataset card and provenance record
- clinician and governance review before any model promotion beyond prototype status

If the gate is missing, the pipeline falls back to the synthetic baseline and records a warning instead of silently training on real data.

## Current release decision

- Heart Disease is `candidate_unvalidated`. Its reported holdout AUC must be treated as suspicious until an independent leakage audit and external/untouched evaluation are complete.
- Diabetes, CKD, liver disease, pneumonia, stroke risk, and sepsis are `synthetic_demo`. Their outputs support UI and workflow demonstrations only.
- Medication intelligence is prototype-grade and may only be used in a clinician-reviewed research context until the real cohort workflow is executed in a secure, approved environment.

Every registry update must include the artifact version, dataset card, model card, metrics reference, provenance metadata, explicit warning, and the security boundary under which the artifact is allowed to run. Promoting a model to `validated` requires documented approval, reproducible training, calibration and subgroup analysis, and external or untouched validation.

## Institutional review expectations for MIMIC-IV or equivalent data

For MIMIC-IV, eICU, or equivalent restricted clinical datasets:

- the dataset must be used only under an approved institutional data-use agreement
- de-identification and secure storage requirements must be satisfied before any local processing
- the training environment must be isolated from public repos and unapproved workstations
- the dataset provenance, access log, and model training run must be retained for audit
- no credentials or patient identifiers may be committed to Git
- the data path and access gate must be reviewed by the governance owner before training is enabled
