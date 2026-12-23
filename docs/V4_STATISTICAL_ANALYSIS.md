# V4.0 statistical analysis

UCI 519 includes 299 records. Kaplan–Meier survival at day 90 was .763. Known outcomes included 69 deaths and 187 event-free records. Exclude 43 early censorings only from known-status scoring. Unequal loss to follow-up could bias this analysis. Five outer folds grouped 250 identical-input profiles. Fold-local standardization and three inner folds selected C in {.1, 1} by Brier score. One quarter of development folds supplied prediction-set calibration.

Age and sex AUROC .617 increased to .695 with creatinine and ejection fraction. Paired 500-profile-bootstrap interval for the difference .011 to .144, conditional on fits. McNemar p=1 with seven gains and eight losses is descriptive because profiles repeat. At .5 the expanded model had TN 180, FP 7, FN 61 and TP 8. Sensitivity .116, specificity .963 and AP .484. No clinical claim. [Full estimates](../ai/evaluation/v36/mortality.json).
