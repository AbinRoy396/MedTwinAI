# Model Governance and Release Policy

`ai/models/registry.json` is the authoritative inventory of model artifacts, data provenance, release status, and documentation links. A model may not be presented more strongly than its registry status.

| Status | Meaning | API behaviour |
| --- | --- | --- |
| `candidate_unvalidated` | Uses real data but has not passed leakage audit, nested cross-validation, and independent validation. | Returns an explicit warning and requires clinician review. No diagnostic claim. |
| `synthetic_demo` | Trained or evaluated using synthetic data. | Returns `Demo Result` with synthetic evidence labeling. |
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

- Heart disease, diabetes, CKD, liver disease, and PneumoniaMNIST are `candidate_unvalidated` public benchmarks.
- Stroke risk and sepsis are `synthetic_demo` workflow demonstrations.
- The `validated` status remains reserved. Historical API fields named `trust` carry a model score for compatibility. Clinical uncertainty is explicitly unestimated.
- Medication intelligence is prototype-grade and may only be used in a clinician-reviewed research context until the real cohort workflow is executed in a secure, approved environment.

Every registry update must include the artifact version, dataset card, model card, metrics reference, provenance metadata, explicit warning, and the security boundary under which the artifact is allowed to run. Promoting a model to `validated` requires documented approval, reproducible training, calibration and subgroup analysis, and external or untouched validation.

## Evaluation required before a clinical claim

- **CKD.** The reported within-cohort AUROC is 1.000. The exploratory missingness-only comparison reaches .823, and several inputs are diagnostic measurements with unresolved timing. Lock an assessment-time definition and audit measurement availability, site workflow, and missingness before verifying the existing artifact on a separate patient-disjoint cohort. The current analysis cannot establish leakage or its absence. [CKD audit](evaluation_reports/ckd.md#kidney-feature-leakage-audit) · [Operating-point audit](evaluation_reports/public_operating_point_audit.md)
- **Liver.** The current holdout missed 43 of 102 positive examples. Report errors by prespecified subgroups and intended-use context on independent data before requesting a new operating point. [Liver report](evaluation_reports/liver_disease.md)
- **Heart and diabetes.** Heart performance differs by site, and the target is historical angiographic classification. The historical diabetes cohort represents adult women of Pima Indian heritage. Define intended populations, index time, and prevalence before external evaluation. [Heart report](evaluation_reports/heart_disease.md) · [Diabetes report](evaluation_reports/diabetes.md)
- **Minimum evaluation.** Preserve predictions from a locked artifact on the independent evaluation set. Report AUROC, average precision with the prevalence baseline, threshold-specific sensitivity, specificity, false negatives, PPV and NPV, Brier score, calibration intercept and slope, calibration plots, and denominators and uncertainty intervals for prespecified subgroups. Account for clustering and quantify variation across sites and time periods. The current aggregate scores cannot reconstruct AUPRC. The existing fixed-prediction bootstrap does not quantify model-development or deployment uncertainty. [TRIPOD+AI](https://www.bmj.com/content/385/bmj-2023-078378)

## Institutional review expectations for MIMIC-IV or equivalent data

For MIMIC-IV, eICU, or equivalent restricted clinical datasets:

- the dataset must be used only under an approved institutional data-use agreement
- de-identification and secure storage requirements must be satisfied before any local processing
- the training environment must be isolated from public repos and unapproved workstations
- the dataset provenance, access log, and model training run must be retained for audit
- no credentials or patient identifiers may be committed to Git
- the data path and access gate must be reviewed by the governance owner before training is enabled
