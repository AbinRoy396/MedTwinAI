# Offline development replay

## Selective prediction plan

Before measuring selective results, fix retained fractions of 100%, 95%, 90%, 80% and 70% on the public CSV development panel. Apply to both existing procedures, including the rejected candidate. Rank out-of-fold predictions by absolute distance from their own training-derived cutoff. Keep the floor of each fraction times n, breaking ties by stable row order. Count retained errors, withheld labels, age-group abstentions and full-panel correct decisions. This retrospective ranking is descriptive and cannot be used as a live threshold. The full-panel results have already been seen. No independent confirmation or promotion.

## Diabetes replay

Use [the public CSV mirror](https://github.com/jbrownlee/Datasets/blob/master/pima-indians-diabetes.data.csv) only for exploratory development. The script pins its normalized SHA-256. Run from the repository root using the research environment.

    python -m scripts.v5_diabetes_review PATH_TO_CSV

A stratified 75% development sample with seed 42 gives 576 rows. Exclude the other rows from scoring and fitting. The mirror has a different representation from the V5 ARFF. Full development refitting returned cutoff 0.30046 versus the recorded 0.28290. Equivalence of splits and artifacts remains unverified. Never treat this experiment as an independent panel or a replay of the private refit.

Use five outer profile-grouped folds and four inner folds. Compare the V5 selection procedure with stronger regularization (C=0.05). Summarize paired Brier differences conditional on the fitted folds. Resampling profiles cannot account for retraining uncertainty. Compute exact linear interventional SHAP contributions in log odds on the new logistic procedure only, using outer training rows as background after independent column processing. Verify reconstruction, compare alternate background means and perturb glucose by one unit. Only aggregate summaries leave the process.

## Twin learning

Run python -m scripts.v5_twin_learning for the initial study. The second study is exploratory after the initial shift failure. It uses disjoint seeds and a mixed training population. Both studies use simulated oscillations, noise and linear change. Split conformal bands are marginal. Coverage can differ substantially across populations. All models remain offline.

## Results and limitations

The stronger penalty increased missed positives from 42 to 44 and false positives from 107 to 110. Reject promotion. On this development split, the strongest mean absolute contribution was glucose. A one-unit glucose increase changed the leading attribution for 8 of 576 profiles. The reported background shift is the fold mean absolute difference in contributions when retaining alternate training rows. The explanations describe the fitted model. They cannot establish causality or accuracy. The private V5 refit still requires its own replay.

At the prespecified 80% target the reference retained 460 of 576 profiles, made 79 false positive and 22 false negative decisions and withheld 38 positives and 78 negatives. The retained risk of 101/460 excludes 116 withheld cases. See [all five coverage targets](../ai/evaluation/v5/diabetes_review.json).

Run python -m scripts.v5_twin_learning --recovery for the [mixed training study](../ai/evaluation/v5/twin_recovery.json). Extra Trees reduced MAE versus persistence for all five horizons on each of two synthetic panels of 1,000 profiles. Matched 60-day coverage was 87.2% and shifted 90-day coverage was 86.6%, below 90%. Reject runtime promotion. The earlier [direct ridge comparison](../ai/evaluation/v5/twin_learning.json) shows large errors under shift. The shifted recovery panel uses a pattern family included during recovery training, with separate profile seeds.

## Engineering checks

The authenticated simulation output now includes the applied multiplier, input bounds, per-horizon changes, clipping and extrapolation flags. The quality summary counts source diversity, unknown sources, missing units and ambiguous UTC days without returning source identifiers. Previously stored snapshots may lack those fields. The existing bands remain illustrative.

Use app.twin_replay.RevisionBuffer in an authorized single-encounter offline process. Each append requires write authorization and each snapshot requires read authorization. A later record with the same source and reference supersedes the prior one as of its recording time. An explicit null withdraws the value. The buffer has no durable storage. Concurrent replay tests cover threads in one process. Production event ingestion and external patient linkage are outside this test.

Run python -m pytest backend/tests/test_v5_twin_replay.py backend/tests/test_v5_development_review.py backend/tests/test_twin_forecast.py backend/tests/test_twin_multidisease.py from the repository root with backend on PYTHONPATH. Hosted isolation evidence for the original checkpoint is [run 51251577708](https://github.com/AbinRoy396/MedTwinAI/actions/runs/51251577708). Optional hardware and environment skips remain separately tracked.
