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
