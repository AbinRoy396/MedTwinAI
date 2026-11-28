# MedTwinAI Project Bible

Version: 2.0

## Purpose and safety boundary

MedTwinAI is an educational clinical decision-support prototype. It demonstrates patient-history import, risk-model interfaces, medication-rule checks, clinician review, and export. It is not a medical device, has not been validated for patient care, and must not be used to diagnose, triage, prescribe, or change treatment.

## Current scope

The runnable MVP includes:

- A Next.js dashboard and FastAPI API.
- A longitudinal synthetic/demo patient timeline with imported encounters, measurements, medication events, predictions, and reviews.
- Explicit allergy status (`unknown`, `none_known`, or `known`), reaction history, and a versioned medication catalog. Rule matches cover only recorded names and the catalog's listed aliases.
- Five public-data research prediction models: heart disease, diabetes, chronic kidney disease, liver disease, and PneumoniaMNIST. They are research benchmarks, not clinically validated models.
- Two synthetic-only demonstration models: stroke risk and sepsis. These demonstrate interface/workflow behavior only and are not evidence of clinical performance.
- Optional signed-in roles, patient assignment, research consent, and access audit for local synthetic data.
- JSON persistence for standalone use and PostgreSQL persistence in the Compose stack.

## Model and data classification

| Model group | Data basis | Permitted interpretation |
| --- | --- | --- |
| Heart disease, diabetes, CKD, liver disease, pneumonia | Public research benchmarks documented in the model registry, dataset cards, and evaluation reports | Unvalidated research outputs; use sample inputs and require review |
| Stroke risk and sepsis | Synthetic demonstration data | Workflow demonstration only; no clinical validity |
| Medication rules and digital-twin simulation | Versioned local prototype rules and explicit simulation assumptions | Testable software behavior, not a clinical recommendation or causal effect |

The registry at `ai/models/registry.json` is authoritative for artifact status and provenance. A public dataset does not make a model clinically validated. Restricted datasets such as MIMIC-IV require credentials, institutional authorization, and a separate secure environment. Never commit patient identifiers, restricted data, or credentials.

## Product boundaries

Included: sample-data workflows, validation and review surfaces, provenance-aware timeline views, medication catalog checks, evaluation tooling, and reproducible local tests.

Excluded: real hospital deployment, autonomous clinical decisions, production identity management, treatment selection, claims of generalization to untested populations, and access to restricted cohorts from this repository's default setup.

## Architecture

- **Frontend:** React 19, Next.js 15, TypeScript, and Tailwind CSS.
- **API:** FastAPI and Pydantic, served by Uvicorn.
- **Storage:** PostgreSQL 16 with SQLAlchemy and Psycopg in Compose; local JSON storage for standalone demo use.
- **Research models:** scikit-learn and PyTorch as required by the selected experiment.
- **Verification:** pytest, HTTPX, Playwright, and the repository CI workflow.

The system has four primary layers: dashboard, API and access controls, timeline/storage, and research model/rule services. See [the architecture diagram and demo walkthrough](docs/college-submission.md) and [the README](README.md) for executable setup instructions.

## Release and governance requirements

Before a tagged college/demo release:

1. Reproduce the documented demo from a clean checkout.
2. Pass backend, frontend, browser, authenticated-workspace, PostgreSQL, and backup/restore checks in CI.
3. Regenerate and review each model report; thresholds must be selected without the final evaluation set.
4. Publish the exact demo inputs, model/data versions, exclusions, split, metrics, and limitations.
5. Keep research-model warnings visible and medication outputs bounded to their actual catalog coverage.

Passing these checks establishes reproducibility of the prototype only. It does not establish clinical validity or readiness for deployment.

## Future research

Independent intended-use validation, governance-approved cohorts, robust data interoperability, prospective workflow evaluation, and security/privacy review remain future work. Any future work involving human-subject data requires institutional approval and dataset-specific access controls.
