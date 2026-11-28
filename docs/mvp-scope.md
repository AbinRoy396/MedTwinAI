# MVP Scope and Project-Bible Alignment

The Project Bible describes the intended product direction. This repository is an MVP, so it demonstrates the clinical decision-support workflow without claiming hospital readiness.

| Project-Bible objective | MVP implementation |
| --- | --- |
| Disease prediction | The dashboard runs the heart-risk catalog example. Seven prototype condition routes are discoverable through `GET /conditions`. |
| Explainable AI | Heart-risk results show the plain-language summary and top contributing input features. |
| Trustworthy AI | Model confidence, the registry warning, required review, and bounded input validation. |
| Clinical decision support | The dashboard records a review decision under the shared demo identity and shows it in patient history. |
| Web application | Next.js dashboard with sample EHR import, prediction history, and medication summary export. The FastAPI documentation exposes the wider API surface. |
| Digital Twin | The Compose stack persists demo profiles, imported encounters, vitals, medications, predictions, and reviews in PostgreSQL. The standalone API also supports a local JSON store. |
| Authentication and patient management | The optional signed-in workspace provides roles, patient assignments, research consent, and audit records for synthetic data. Institutional identity and governance are clinical release gates. |

## Completion plan

1. Review the Project Bible, identify gaps in the runnable prototype, and establish an automated test baseline.
2. Connect the existing import, prediction, explanation, review, and patient history APIs in one dashboard workflow.
3. Verify a clean local build and exercise the demo with two patients to check that predictions and reviews are linked correctly. The walkthrough and commands are in the [README](../README.md).
4. Before a clinical release, obtain approved cohort access and independent validation. Implement authenticated roles, consent, secure longitudinal storage, and an audit trail, then complete institutional review.

## Safety boundary

The included models use small prototype datasets and are not clinically validated. They must not be used to diagnose, triage, or make real care decisions. The input ranges reject obviously invalid payloads but do not replace clinical data-quality checks. Any production follow-on needs validated datasets, bias and performance evaluation, authentication, audit logging, privacy controls, and clinician governance.
