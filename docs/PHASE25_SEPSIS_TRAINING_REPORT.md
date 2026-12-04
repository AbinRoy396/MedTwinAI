# Phase 25 sepsis baseline training

Fit class-weighted logistic regression and histogram-gradient boosting on the public subset using CPU with a two-thread cap. Split 70/15/15 by official patient-file identifier, stratified by source and whether any positive label occurs through hour 48. Train/validation/test each have 1,680/360/360 patients and 69/15/15 positive patients in that window. Validation average precision selected balanced logistic. Separately choose maximum validation sensitivity with specificity at least 0.85; the cutoff was 0.6099507782. The selected model alone was scored against the test partition after selection.

| Holdout | Hours | Positives | Accuracy | Balanced accuracy | Sensitivity | Specificity | Precision | F1 | AUROC | AUPRC (AP) | Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Internal grouped holdout | 12,615 | 140 | .8483 | .6090 | .3643 | .8537 | .0272 | .0506 | .6379 | .0458 | .2137 |

Counts TN/FP/FN/TP = 10,650 / 1,825 / 89 / 51. Held-out calibration intercept was -4.445 and slope .760 from a diagnostic logit regression. The scores should not be read as calibrated risks. Always-negative would achieve 98.9% accuracy and zero sensitivity. The test positive fraction is 1.11%, far below the false alert burden implied by the score. Bootstrap resampling of entire holdout patient records (120 draws) produced 95% percentile intervals of .516–.746 for AUROC, .015–.119 for AUPRC, .203–.539 for sensitivity, and .834–.868 for specificity. These are internal uncertainty estimates for the sampled sites, not external validation.

Logistic and boosted fitting plus validation took 0.54 s and 0.93 s. Total preprocessing, bootstrapping and packaging took 8.39 s. No GPU training. Reproduce via `python -m scripts.phase25_fetch_sepsis` and `python -m scripts.phase25_train_sepsis` in the existing Phase 21 environment. Artifacts remain offline.

Secondary frozen-cutoff analysis detected at least one positive alert in the first six supplied positive hours for 9 of 11 eligible test patients. Four test-positive patients had their first positive label at the observation boundary and were excluded from this descriptive analysis. This is post hoc, uses the release's label position as a proxy, and does not supply a prospective onset-detection estimate. No model or cutoff changed.
