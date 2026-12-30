# Recovery decisions

All six original failures stand. The [fresh original table](V166_ALL_28_MODELS.md) separates candidate development and site replay. [Experiment metadata](../ai/evaluation/v166/model_recovery_experiments.json) include hashes, ordered inputs, intervals, confusion counts and calibration. All fits remain private and research-only.

| Parent | Defect | v1.6.6 comparison | Disposition |
|---|---|---|---|
| CKD | Permuted supervision, reversed appetite encoding and zero specificity after correction | Balanced logistic regression 99.67% development accuracy | Require independent 24-feature cohort and missingness audit |
| Diabetes | Permuted labels and all-positive decisions | 75.35% development accuracy | Require matched Pima predictors with separate subjects |
| Liver | Permuted labels and no positive calls | 61.92% development accuracy | Require matching ILPD lab panel and reference diagnosis |
| CheXpert | Development stub with constant decisions | No authorized training archive identified | Obtain [Stanford access](https://stanfordmlgroup.github.io/competitions/chexpert/) and independent test images. Reserve all 234 local validation images |
| Heart | Duplicate Cleveland rows, wrong exported ordering and globally fitted transformations | Frozen v1.7 candidate tested at two sites | Reject for inadequate VA specificity |
| HGB | Whole-cohort imputation | Same coronary endpoint and candidate | Original remains failed |

The first three runs use C 0.3, balanced class weights, grouped five-fold development, fold-local mean imputation with missing indicators and scaling. Public holdouts and applicable Phase22 liver test features were excluded. Compare with [nested development](../ai/evaluation/v17/README.md). Their source datasets were previously examined. No newly identified source demonstrated compatible predictors, an independently verified outcome and independent patients for these three models. Different symptom and lab contracts preclude substituting UCI 529 for Pima. Confidence intervals on development predictions omit selection uncertainty.

For [UCI coronary disease](https://archive.ics.uci.edu/dataset/45/heart+disease), preserved Cleveland coding, treated zero BP and cholesterol as missing, removed duplicate and training matches, and used original fitted feature order. The frozen ExtraTrees candidate scored 75.61% on Switzerland and 76.26% at VA. Specificity was 62.50% and 45.10%. The original HGB reached 80.39% VA specificity. Eight negatives limit Swiss evidence. No patient identifiers permit definitive person separation. These are previously examined geographic cohorts, newly scored with this candidate. See [paired site metrics](../ai/evaluation/v166/external_validation.json).
