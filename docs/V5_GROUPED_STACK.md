# Public renal and liver development stack

The V5 procedure sacrificed liver specificity and missed the renal sensitivity floor. Test whether regularized fusion of linear and nonlinear predictors improves the sensitivity and specificity margins without harming probability calibration. Use cached public UCI ILPD and CKD data under the V5 exclusions. Preserve liver log transforms and the five-field renal background restriction. Group by the complete retained predictor vector. This limits exact profile reuse and cannot prove subject independence.

Compare median-imputed robust logistic regression (C 0.25) with a logistic stack (C 1) of its logit and a 96-tree Extra Trees logit (minimum leaf 6). Clip component probabilities to [0.001, 0.999] before conversion. Generate four inner grouped out-of-fold predictions for each learner. Fit the meta-model on these predictions. Obtain the class margin cutoff separately per arm on development predictions. Only the five outer grouped holdouts estimate procedure performance. Use the existing simultaneous margin rule and original model gates. The inner stack predictions are fitted meta-model values and are used only for threshold fitting.

Require improved sensitivity and specificity, no increase in Brier and all original screens before considering further study. Report descriptive paired changes using 500 bootstrap samples of entire predictor groups and age slices below and above the 60-year boundary where supported. No confirmatory claims, tuning on outer folds, or promotion.

## Observed changes

[Aggregate evidence](../ai/evaluation/v5/grouped_stack.json) covers 229 renal rows in 194 profiles and 323 liver profiles. The comparison is against the logistic component on matched outer folds. The reported decisions use training-specific thresholds. Continuous metrics and calibration use the probability score. The separate fixed 0.5 confusion tables do not determine acceptance.

Task | Procedure | Sensitivity | Specificity | FN | FP | AUROC | Brier
--- | --- | --- | --- | --- | --- | --- | ---
CKD | Logistic | .800 | .714 | 29 | 24 | .875 | .13564
CKD | Stack | .772 | .929 | 33 | 6 | .889 | .11185
Liver | Logistic | .702 | .579 | 68 | 40 | .720 | .18174
Liver | Stack | .693 | .600 | 70 | 38 | .714 | .18182

Reject both. In CKD the stack reduced false alarms by 18 but missed four more positives. The paired Brier change was −.0238 (95% interval −.0366 to −.0119), while sensitivity fell by .0276 (change interval −.0590 to −.0029). For liver, two fewer false positives came at the cost of two more misses and the Brier change interval included zero. The intervals describe the fitted out-of-fold predictions. They omit retraining uncertainty and do not adjust for multiple comparisons.

## Replay

Use the tabular research environment with scikit-learn 1.7.2. Supply a directory containing the cached public ckd.csv and ilpd.csv. The loader checks source hashes, removes historical evaluation profiles, then checks the development row counts. Keep the output separate from existing evidence.

~~~powershell
python -m unittest scripts.test_v5_grouped_stack
python -m scripts.v5_grouped_stack $PublicDataDirectory --out .\stack-replay.json
~~~
