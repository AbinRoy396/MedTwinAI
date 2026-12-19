# MedTwinAI v1.6 final audit

## Verdict

**PARTIAL — VALIDATION FAILURES OR BLOCKERS REMAIN**

## Work completed

- Confirmed the required branch and baseline commit; working tree was initially clean.
- Recovered the original seven Phase 22/25 offline research artifacts, their data, split records, checksums, and replay evidence from the prior D: drive directories.
- Replayed the v1.5 saved model baselines: 1,109 stroke records and 1,313 sepsis rows; all stored held-out predictions, data/split hashes, and 1,000 bootstrap checks verified.
- Replayed all five original Phase 22 models from original external checkpoints against their held-out data. Test metrics match recorded metrics within floating-point tolerance.
- Replayed both original Phase 25 models against the original saved held-out inputs and labels; fresh scores exactly match saved score arrays.
- Verified every release artifact's SHA-256 and loading in the supported Python 3.12 environment. Fixed the CheXpert architecture mapping in the probe; resolved two joblib load errors by using the compatible NumPy/joblib environment.
- Trained and compared four stroke candidates without selecting on test data. The best validation candidate under the declared 70% sensitivity rule had worse held-out sensitivity and calibration; it was not adopted.
- Independently replayed five public release artifacts (CKD, diabetes, heart disease benchmark across three external sites, liver disease, and PneumoniaMNIST); exported a 28-entry inventory and machine-readable per-model results.

## Coverage and application tests

Persisted model inventory: 28. Independently replayed: 14 PASS (50.00%). Predictive FAIL: 0. BLOCKED: 14. The stroke candidate is not treated as an artifact validation PASS or as a replacement.

The saved local v1.6 run reports backend `696 passed, 31 skipped, 0 failed`; a separate targeted run reports `117 passed`; frontend TypeScript check and production build completed; 3 browser end-to-end tests passed. On PR CI, the backend suite reported `612 passed, 118 skipped`; authenticated workspace/security reported `100 passed, 3 skipped`; browser E2E reported `4 passed, 3 skipped`; PostgreSQL backup/restore passed. The backend and authenticated workspace runs are separate suites and their counts are not added together. CI skipped additional browser cases. The local full backend run also skipped PostgreSQL/workspace and opt-in deployment/security tests.

## Remaining limitations

- Fourteen release artifacts lack independently reproduced held-out predictive metrics.
- The stroke accuracy increase comes with reduced sensitivity and worse calibration.
- Medication safety, external ECG/imaging validation, and Digital Twin temporal forecasting remain unevaluated.
- Sepsis positive counts are small (seven positives in v1.5; 15 test patients in Phase 25). Phase 22 ECG has 48 test records.
- This audit provides retrospective computational reproducibility only, not clinical validity.

## Delivery

The working branch is `feature/v16-independent-validation`. Commit `c6c41a61a2e159fcb7b803c895096add91ab1bdf` contains the primary implementation and evidence. Pull request [#8](https://github.com/AbinRoy396/MedTwinAI/pull/8) is open against `main`. Both push-triggered [Actions run 49628506160](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49628506160) and PR-triggered [Actions run 49628666128](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49628666128) passed. The final audit update is being committed on the same branch. No merge, release, or tag was made.
