# MedTwinAI v1.1 — verification and release gate

**Status: verification pending.** This document records a source inspection, not an executed test run or clinical approval.

## Scope inspected

- `backend/app/medication_expansion.py` contains seven additional US-label product summaries and selected interaction partners.
- `backend/tests/test_v11.py` includes parameterized synthetic-fixture, label/normalization, interaction-order, exposure-boundary, and CKD-context checks.
- `docs/MEDICATION_V1.md` documents the earlier v1.0 baseline and its limitations.

The seven expanded products are amlodipine, atorvastatin, spironolactone, empagliflozin, dapagliflozin, furosemide, and glimepiride. Their presence in source code is **not** independent verification of each source's label version or clinical correctness.

## Source-level CI fix applied

The v1.1 test module imports `scripts.evaluate_renal_review`, but the existing backend Docker image copied only `backend`, `ai`, and `digital_twin`. The CI backend pytest job therefore could not import the synthetic evaluator in that image. This branch now copies `scripts` into both Docker build targets and explicitly invokes the synthetic evaluator in the Compose CI workflow. **These changes are committed but have not been verified by an executed CI run.**

## Required verification before merging into main

1. Run the complete backend test suite on the current branch, recording pass/fail/skip counts and environment. The previously reported 531 passes predate the v1.1 edits.
2. Run `backend/tests/test_v11.py` with PostgreSQL-backed integration tests and confirm all migrations on a disposable database.
3. Run `npm run build` in `frontend`, then exercise authenticated patient and clinician workflows in a real browser.
4. Verify grant revocation, expiry, cross-patient denial, medication reference authorization, clinician approval, and release boundaries under concurrent requests.
5. Independently check every added DailyMed set ID, label revision, jurisdiction, section number, interaction claim, and selected adverse effect against the actual source. Flag any unsupported or outdated claim.
6. Check medication normalization, strengths, formulations, and routes. Never treat a shared ingredient as proof of equivalent formulations or doses.
7. Run the synthetic scenario evaluator and report confusion counts as **agreement with project-authored expectations**, not clinical sensitivity or specificity.
8. Check the Git history and ignored artifacts for credentials. Verify that temporary credentials are revoked; do not print secret values.
9. Verify the legacy personalized-dose and automated-prescribing routes remain disabled.
10. Reproduce the PostgreSQL/FastAPI/Next.js live workflow and persistence after restart. If Docker is unavailable, mark Docker verification as blocked.

## Clinical and deployment boundaries

MedTwinAI is an academic decision-support prototype. No independent clinician or pharmacist review, clinical validation, Indian prescribing-jurisdiction clearance, or production deployment authorization is implied by these changes. Medication alerts are for clinician review; unsupported combinations must remain explicitly uncertain. Temporal associations must not be described as proven adverse-effect causality.

## Verification record

| Check | Result | Evidence / log |
| --- | --- | --- |
| Full backend regression | Not run in this review | Pending |
| v1.1 targeted tests | Not run in this review | Pending |
| PostgreSQL migration and authorization | Not run in this review | Pending |
| Next.js production build | Not run in this review | Pending |
| Browser workflow and persistence | Not run in this review | Pending |
| Source-by-source clinical evidence audit | Not independently reviewed | Pending |
| Independent qualified clinical review | Not completed | Pending |

Update this table only with actual executed results and traceable artifacts.
