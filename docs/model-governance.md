# Model Governance and Release Policy

`ai/models/registry.json` is the authoritative inventory of model artifacts, data provenance, release status, and documentation links. A model may not be presented more strongly than its registry status.

| Status | Meaning | API behaviour |
| --- | --- | --- |
| `candidate_unvalidated` | Uses real data but has not passed leakage audit, nested cross-validation, and independent validation. | Returns an explicit warning and requires clinician review. No diagnostic claim. |
| `synthetic_demo` | Trained or evaluated using synthetic data. | Returns `Demo Result`, trust score `0`, and no clinical-style recommendation. |
| `validated` | Reserved for future independently validated models with approved governance. | Not currently assigned to any artifact. |

## Current release decision

- Heart Disease is `candidate_unvalidated`. Its reported holdout AUC must be treated as suspicious until an independent leakage audit and external/untouched evaluation are complete.
- Diabetes, CKD, liver disease, pneumonia, stroke risk, and sepsis are `synthetic_demo`. Their outputs support UI and workflow demonstrations only.

Every registry update must include the artifact version, dataset card, model card, metrics reference, and an explicit warning. Promoting a model to `validated` requires documented approval, reproducible training, calibration and subgroup analysis, and external or untouched validation.
