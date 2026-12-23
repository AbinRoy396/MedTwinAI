# V4.1 engineering checkpoint

The V4 tracker remains the historical baseline. This checkpoint covers the following engineering work. All methods are offline and have no clinical authorization.

| V4 phase | Delivered | Remaining |
|---|---|---|
| 41–43 | Shared eGFR history cutoff for the filter and trend, observation age, gaps, rolling mean, replay and invalid input checks | Broader modalities, provenance and versioned corrections |
| 44 | Synthetic single-profile baseline, sample variability and change from prior mean | Real longitudinal validation |
| 63 | Binary model monitoring of feature and prediction distributions, missingness, observed prevalence, calibration bias and Brier score | Representative reference cohorts and prospective monitoring |
| 64 | Offline worker rejects boolean labels, reversed classes and coerced thresholds before tabular inference | Independent model validation remains separate |
| 85, 87 | CI compares model identity, algorithm family, three decision columns and route to the frozen registry, with digest format and uniqueness checks | Independent review of figures and research claims |

## Reproduce from the repository root

Use the project backend test environment and run the following commands.

    python -m scripts.v41_registry
    python -m scripts.v39_evidence
    python -m pytest -q backend/tests/test_v41_engineering.py backend/tests/test_v25_transfer.py

The registry check reads metadata only. Continue using the original artifact audit for binary verification.

## Offline usage

Call app.research_longitudinal.baseline_at(points, cutoff) only after authorization and selection of a single profile. Use offset-aware timestamps. The baseline requires three prior observations plus the latest, with at least 24 hours between readings and distinct UTC dates. This engineering convention allows historical variability to be calculated without including the latest reading. It has no clinical threshold interpretation. Resolve corrections upstream. Ambiguous same-day histories return None.

For app.research_drift.compare_windows(reference, current, features=["x"]), provide two lists of tuples such as ({"x": 2.0}, 0.25, 0). Select comparable populations, units, artifact, endpoint and follow-up rules before analysis. Use None for a missing feature or outcome. Each window reports total and labeled counts. Bias is mean predicted probability minus observed prevalence on labeled rows. Missing outcomes can bias these summaries. KS is the maximum absolute distance between empirical cumulative distributions of observed values. An empty measured column produces no distance. No alert threshold or automatic retraining is enabled.

Keep the VinDr confirmation attempt closed under the existing protocol. See [offline eligibility](V34_VINDR_OFFLINE_GUIDE.md). All original model and candidate decisions remain unchanged.
