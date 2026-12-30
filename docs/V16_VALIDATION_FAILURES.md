# v1.6 validation failures and blockers

## Confirmed blockers

1. **Fourteen release artifacts lack fresh held-out predictive replay evidence.** This includes three medication models, two fusion models, ECG, Chest X-ray, the non-public CKD/diabetes/heart/liver/pneumonia variants, and release stroke/sepsis demo artifacts. Five public release models (CKD, diabetes, heart benchmark, liver and pneumonia) were independently replayed. Exact hashes and load results are in `ai/evaluation/v16_artifact_probe.json`; per-model results are in the CSV/JSON inventory.
2. **Stroke improvement objective not met safely.** The validation-selected Random Forest has higher accuracy and fewer false positives, but held-out sensitivity is 65.22% (versus 78.26% baseline), false negatives rise from 10 to 16, and Brier worsens from 0.0389 to 0.1029. It is not adopted.
3. **Medication safety evaluation is unavailable.** No independent labeled cases were used to measure serious interaction detection, contraindication false negatives, abstention, or coverage.
4. **Digital Twin forecast validity is unevaluated.** No forecast test set, temporal replay metrics, or prediction interval coverage was generated.
5. **PostgreSQL-backed integration/security and browser suites were skipped in the prior run** where authenticated PostgreSQL, opt-in isolated deployment, or a migrated synthetic workspace was required. Exact skips are listed in `tmp/safety16-full.log`.

## Compatibility issue resolved

On Python 3.10 with NumPy 1.26.4 and joblib 1.4.0, `fusion_model_gbdt.joblib` and `tabular_model_hgb.joblib` raised `ValueError: <class 'numpy.random._pcg64.PCG64'> is not a known BitGenerator module.` The recovered Python 3.12.10 environment with NumPy 2.5.4, scikit-learn 1.7.2, and joblib 1.6.0 loaded both unchanged artifacts successfully. Pin and use the compatible environment for future deserialization.

The CheXpert DenseNet checkpoint initially failed a strict load against the application wrapper because its state keys are those of a direct torchvision DenseNet121. The audit loader now reconstructs the saved architecture and strict-loads the seven-label checkpoint. This is an architecture mapping correction; it does not validate prediction quality.

## Existing suite findings

The saved v1.6 backend test run reports 696 passed and 31 skipped, with no failed tests. Skips include authenticated PostgreSQL/workspace tests, deployment isolation, Torch-specific tests under the default test environment, and opt-in browser tests. Three Playwright cases passed and the Next.js production build and TypeScript check completed. These are prior logged results, not a claim that every suite required by the v1.6 request was run.
