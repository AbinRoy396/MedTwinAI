# Phase 25 cross-sectional stroke-status training

This offline task classifies the NHANES 2017–2018 respondent answer to whether a health professional ever told them they had a stroke. It provides no incident prediction horizon. Predictors may reflect changes after a reported stroke. Survey weights were not incorporated, so the evaluation is specific to this analytic sample.

Grouped the exact feature profiles, including missingness, before selecting seven seeded stratified folds, with folds 0 and 1 held out as test/validation. There were 580 repeated profiles beyond the first representative of each profile. Different participant IDs can have identical features, so these rows stay in the dataset but do not cross partitions. The study ID is used only for one-to-one joins and split recording. Similar profiles do not establish identity. Partition counts were 4,006/768/785, with 205/43/25 positives. Only the four predefined age, BMI, gender and hypertension-history inputs are used. Median imputation, missingness encoding, numeric scaling and categorical one-hot encoding fit on training only.

Compared balanced logistic, balanced random forest and weighted histogram gradient boosting. Validation AUPRC selected logistic. Validation sensitivity with specificity at least .85 selected threshold .689868. Fit and validation took .028 / .362 / .095 s CPU, respectively. The full run took 2.39 s. Only the selected estimator was evaluated on test.

| n | Accuracy | Balanced accuracy | Sensitivity | Specificity | Precision | F1 | AUROC | AUPRC | Brier |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 785 | .8484 | .6122 | .3600 | .8645 | .0804 | .1314 | .8157 | .1040 | .1921 |

TN/FP/FN/TP = 657/103/16/9. Test prevalence is 3.18%. An always-negative classifier achieves 96.8% accuracy and zero sensitivity. Diagnostic calibration intercept is -3.496 and slope 1.179; scores overpredict positive status and lack deployment calibration. Self-report, survivorship, temporal ambiguity, survey design, and the small positive holdout constrain interpretation. Reproduce using `python -m scripts.phase25_train_stroke_status` in the Phase 21 environment with authorized source files.

A post-fit exact-profile cluster bootstrap (120 draws) gave 95% percentile intervals of .769–.869 AUROC, .059–.222 AUPRC, .174–.557 sensitivity and .837–.889 specificity. These intervals are conditional on the analytic split and do not account for complex NHANES survey sampling. The complete secondary output is in the offline metrics directory.
