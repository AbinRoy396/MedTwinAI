# MVP Scope and Project-Bible Alignment

The Project Bible describes the intended product direction. This repository is an MVP, so it demonstrates the clinical decision-support workflow without claiming hospital readiness.

| Project-Bible objective | MVP implementation |
| --- | --- |
| Disease prediction | Seven prototype condition endpoints, discoverable through `GET /conditions`. |
| Explainable AI | Plain-language clinical summary and the top contributing input features. |
| Trustworthy AI | Model-confidence signal, explicit prototype disclaimer, clinician-review requirement, and bounded input validation. |
| Clinical decision support | Recommendation plus an in-memory clinician decision workflow. |
| Web application | Static live demo and FastAPI Swagger documentation. |
| Digital Twin | Demo-only patient profile with an in-memory prediction timeline; longitudinal data, consent, and persistent storage remain deferred. |
| Authentication and patient management | Deferred: must be implemented with role-based access control and secure persistence. |

## Safety boundary

The included models use small prototype datasets and are not clinically validated. They must not be used to diagnose, triage, or make real care decisions. The input ranges reject obviously invalid payloads but do not replace clinical data-quality checks. Any production follow-on needs validated datasets, bias and performance evaluation, authentication, audit logging, privacy controls, and clinician governance.
