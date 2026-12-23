# MedTwinAI v1.6.1 final audit

## Verdict

**PARTIAL — VALIDATION FAILURES OR BLOCKERS REMAIN**

## Validation

The committed v1.6 inventory is preserved: 28 persisted instances, 14 independently replayed PASS, 0 predictive FAIL, and 14 BLOCKED (50.00%). No previously validated results were removed and no synthetic conformance result was counted as an independent predictive PASS. All 14 blocked artifact hashes and compatible-environment load results remain recorded. The full list of missing data/splits and exact recovery actions is in `V161_VALIDATION_FAILURES.md`.

## Stroke

The comparison candidate has 74.30% accuracy, 65.22% sensitivity, 269 false positives, 16 false negatives, and Brier 0.10291 against original 62.40%, 78.26%, 407, 10, and 0.03886. Paired 95% bootstrap differences and McNemar accuracy comparison are in `V161_STROKE_IMPROVEMENT.md`; they quantify this benchmark only. It is rejected; original remains. This NHANES task is historical self-report classification, not future event prediction.

## Medication and Digital Twin

The rules conformance experiment has 13 synthetic cases and no independent adjudication. Three learned medication checkpoints were trained from generated synthetic data and lack external holdouts. The rolling-origin twin experiment covers 12 fictional profiles and ten indicators at 30/90 days; comparator metrics are in `V161_DIGITAL_TWIN_VALIDATION.md`. Clinical prediction interval coverage and empirical forecasting validity remain unavailable.

## ECG and imaging

The release ECG/CheXpert checkpoints strict-load and hash-verify, but their matching authorized patient-level holdout data/split identities are unavailable. Distinct Phase 22 research checkpoints retain their separate successful internal replay results; these are not transferable.

## Software tests and delivery

This v1.6.1 work ran the full local backend suite: **613 passed, 119 skipped, 0 failed**. The focused v1.6 evidence tests (3 passed) and v1.6.1 evidence tests (2 passed) are included within this full-suite total and are not added again. Python compilation passed for the changed validation scripts. `npm.cmd run build` passed, including Next.js type validation and production output. The v1.6.1 push CI run [49635333959](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49635333959) passed: backend 612 passed/118 skipped; workspace access 100 passed/3 skipped; E2E 4 passed/3 skipped; PostgreSQL migration, backup/restore, production build, and synthetic rolling forecast step passed. The duplicate PR-triggered run [49635352634](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49635352634) also passed. These test suites are separate; counts are not added together. Optional skipped cases are reflected in the suite counts. Docker is unavailable locally; the CI runs supplied the PostgreSQL and live browser coverage.

Branch `feature/v16-independent-validation`; PR #8 against `main`. Commit `c4599ffe3863a6df6d2edd205a3dc914089de855` is pushed. Evaluation assets: `ai/evaluation/v161_all_model_results.{json,csv}`, stroke replay, and medication/twin synthetic conformance JSON. PR #8 remains open; no merge, tag, or release was made.
