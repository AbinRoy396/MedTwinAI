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

Existing v1.6 logs report backend `696 passed, 31 skipped, 0 failed`; a separate targeted run reports `117 passed`; frontend TypeScript check and production build completed; 3 browser end-to-end tests passed. The full backend run skipped authenticated PostgreSQL/workspace and opt-in isolation/security tests. No claim is made that PostgreSQL integration or every requested security/browser test completed.

## Remaining limitations

- Fourteen release artifacts lack independently reproduced held-out predictive metrics.
- The stroke accuracy increase comes with reduced sensitivity and worse calibration.
- Medication safety, external ECG/imaging validation, and Digital Twin temporal forecasting remain unevaluated.
- Sepsis positive counts are small (seven positives in v1.5; 15 test patients in Phase 25). Phase 22 ECG has 48 test records.
- This audit provides retrospective computational reproducibility only, not clinical validity.

## Delivery

The audit artifacts are prepared in the current working branch. No merge, release, or tag was made. Git push and pull request creation remain pending; final commit, PR, and CI identifiers must be recorded after delivery completes.
