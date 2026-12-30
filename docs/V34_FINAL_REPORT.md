# V3.4

All original hashes passed. Synthetic stage tests exercised 500 test fixtures and one training fixture. The score-bundle evaluator retains the historical three-model lock and rejects overlap. Real external inference, eligibility and reference adjudication remain pending. [Custodian guide](V34_VINDR_OFFLINE_GUIDE.md).

## Prospective development specification for V3.5–3.8

Use the previously excluded UCI 519 mortality task only as separate exploratory development. Do not substitute this endpoint for coronary diagnosis. Describe time to death by Kaplan–Meier at 90 days. Exclude event-free censoring before day 90 only from the known-status analysis. Show denominator loss. Compare age and sex against adding baseline creatinine and ejection fraction. Group identical baseline profiles in five outer folds. Tune logistic C in {.1,1} by inner grouped Brier. Split off calibration within each outer training partition, nominal 90% marginal prediction sets. Reject follow-up unless paired AUROC lower bound exceeds zero, Brier improves and coverage reaches .90. No promotion.

Test rolling synthetic eGFR using per-profile historical median increments shrunk toward persistence across 30, 60, 90 and 180 days. Require lower absolute error across all horizons, no future measurements. No neural training on twelve fixtures.
