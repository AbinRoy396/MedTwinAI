# MedTwinAI v1.2.0 — Explainable Digital Twin and Experimental Multi-Disease Forecasting

Stable academic research release for synthetic-data demonstrations. The full project is **MedTwinAI — Explainable and Trustworthy Digital Twin for Personalized Healthcare Decision Support**.

[PR #3](https://github.com/AbinRoy396/MedTwinAI/pull/3) merged into main at [1309a56](https://github.com/AbinRoy396/MedTwinAI/commit/1309a56eab45ecc7791f8edef7b6f00e1e025118). The annotated tag v1.2.0 identifies that merge. Its file tree matches audited commit e9334f5.

## Highlights

- An interactive clinician dashboard distinguishes dated observations from projected values on desktop and mobile.
- Ten indicators span kidney, diabetes, cardiovascular, liver and respiratory research contexts.
- Compare the historical median slope with a hypothetical multiplier, inspect assumptions and switch projection dates.
- PostgreSQL migration 015 stores patient-scoped simulation history, settings, source fingerprints, explanations and results.
- Existing clinician authorization and audit controls cover creation and retrieval, including revoked access.
- A reproducible longitudinal evaluation compares the trend model with carrying forward the latest observation.

## Installation and demonstration

Use Python 3.12, PostgreSQL 16, Node.js 22 or later and an isolated synthetic database. Existing installations must back up the database and apply migrations through 015 before using saved simulations. Use the attached V12_DEMO_SCRIPT.md for the release checkout, provisioning, timed demonstrations and viva briefing.

[Clinician guide](https://github.com/AbinRoy396/MedTwinAI/blob/v1.2.0/docs/V12_USER_GUIDE.md) · [Setup and audit](https://github.com/AbinRoy396/MedTwinAI/blob/v1.2.0/docs/V12_VERIFICATION.md) · [Evaluation table](https://github.com/AbinRoy396/MedTwinAI/blob/v1.2.0/docs/V12_EVALUATION.md)

## Verification

GitHub Actions passed on [main](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49502378505) and on the [annotated release tag](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49502483254) at the same merge commit.

Counts overlap and must not be summed. The final runs listed below had zero failures.

| Workflow | Passed | Skipped |
|---|---:|---:|
| Local backend with PostgreSQL fixtures | 630 | 28 |
| Authenticated forecast, access and regression selection | 43 | 0 |
| Isolated migration tests | 5 | 0 |
| Medication safety browser compatibility | 1 | 0 |
| GitHub Actions Compose demo regression | 545 | 113 |
| GitHub Actions authenticated restored database | 33 | 1 |
| GitHub Actions browser E2E | 1 | 0 |

[PR checks](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49477799749) and [branch checks](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49477793339) passed. The clean frontend install, production build, TypeScript, scoped ESLint, PostgreSQL backup and restore, and live desktop and mobile restart checks passed. An earlier migration lock timeout did not recur during the full and isolated reruns.

Ten authenticated and one opt-in browser case skipped in the local general suite ran separately. The other 17 require Linux isolation, POSIX, OCR, Torch or trusted offline artifacts. CI's JSON configuration skips additional database-specific tests. Physical tablet testing, full penetration testing, optional research dependency certification and independent clinical validation were not performed.

## Research interpretation

Across 12 fictional profiles, ten indicators and two horizons, the last-observation baseline had lower MAE and RMSE than the experimental model in all 20 comparisons. The 2,140 overlapping forecast comparisons are dependent. These results establish no clinical accuracy. The bands are illustrative and uncalibrated.

This scenario modifies mathematical trend assumptions only. It does not estimate treatment effects or predict individual clinical outcomes. The software does not support autonomous prescribing or patient-specific dose adjustment.
