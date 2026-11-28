# MVP Scope and Release Readiness

The Project Bible describes the intended product direction. This repository is an educational prototype, not a clinically validated system or hospital-ready product.

| Area | Current MVP behavior |
| --- | --- |
| Prediction | Five public-data research benchmarks and two synthetic workflow models; the dashboard labels model evidence and requires review. |
| Medication review | Versioned local drug catalog with explicit coverage status, allergy status and reactions, recorded-name/alias matching, and active-medication checks. |
| Patient history | Sample EHR imports, provenance-aware measurements and medication events, correction handling, patient-scoped history, and export. |
| Review and storage | FastAPI/Next.js workflow, standalone local JSON persistence, and optional Compose PostgreSQL/authenticated workspace for synthetic records. |
| Evaluation | Reproducible research-model reports, labeled medication-rule conformance scenarios, and a separate assumption-driven simulation check. |

## Roadmap status

| Roadmap step | Implementation and evidence | Release status |
| --- | --- | --- |
| 1. Establish the release baseline | The [README](../README.md) documents a clean-checkout Compose demo, backend tests, frontend build, browser demo, model report regeneration, and medication/simulation evaluations. The CI workflow additionally covers authenticated PostgreSQL workspace and backup/restore. | Verified locally: 59 backend tests passed, 1 skipped; frontend production build passed; browser workflow passed against isolated JSON-backed services. Compose/PostgreSQL, authenticated workspace, backup/restore, and full CI remain unverified because Docker is unavailable here. |
| 2. Allergy and medication coverage | Structured allergy status and reaction history coexist with legacy records. The versioned catalog distinguishes matches, no match within coverage, missing status, and unsupported drugs. Automated cases cover aliases, unknown/none-known status, inactive medications, and unsupported drugs. | Implemented; see backend tests and [medication rule evaluation](evaluation_reports/medication_rules.md). Conformance cases are software checks, not clinical sensitivity estimates. |
| 3. Patient history | Import normalization preserves encounter provenance, units, measured/recorded timestamps, medication events, patient assignments, corrections, and repeated-import handling. History and exports expose the corresponding records. | Backend regression coverage and browser patient-switching/reload workflow passed. PostgreSQL persistence and API-container restart checks remain pending in Docker CI. |
| 4. Model evidence | Five benchmark reports include dataset versions, exclusions, splits, training-only threshold selection, baselines, confusion matrices, precision/recall/F1, calibration, uncertainty, and limitations. CKD has a feature-timing/leakage audit; diabetes and liver reports include subgroup error review. | Reports and artifacts regenerated from the README commands, and required report fields were checked. No independent compatible dataset is available for most models; held-out sites for heart disease are not intended-use validation. |
| 5. Rules and simulation | A labeled synthetic scenario set measures expected versus observed alert behavior by category. A separate report defines a 12-hour synthetic systolic-pressure target and compares the simulator with persistence under explicit assumptions. | Reproducible software evaluation only. Neither report establishes clinical safety or real-world predictive performance. |
| 6. College submission | [Submission materials](college-submission.md) include a synthetic patient walkthrough, architecture diagram, results, limitations, and viva notes. | Materials are prepared; do not tag a release until the complete CI workflow passes and the exact verified revision is identified. |

## Release gates

Before tagging a college/demo release, reproduce the documented demo from a clean checkout and pass backend, frontend, browser, authenticated-workspace, PostgreSQL, and backup/restore checks in CI. Review the generated model reports and confirm each threshold was selected without using the final evaluation set. Record the exact revision and demo inputs. Passing these checks establishes prototype reproducibility only; it does not establish clinical validity.

## Safety boundary

The included models use research or synthetic datasets and are not clinically validated. They must not be used to diagnose, triage, prescribe, or make real care decisions. Medication rules cover only listed drug names and aliases; they do not infer class cross-reactivity. Input validation does not replace clinical data-quality checks. Any production follow-on needs intended-use validation, privacy and security controls, approved cohorts, prospective workflow evaluation, and clinician governance.
