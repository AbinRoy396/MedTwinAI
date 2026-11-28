# Heart Disease Evaluation Report

## Version 2 public benchmark

Version 2 uses a named-column logistic regression pipeline fitted on Cleveland only. It classifies the historical UCI angiographic disease label (`num > 0`). Inputs are age, sex, chest pain category, resting blood pressure, cholesterol, fasting blood sugar category, and resting ECG category. The candidate excludes fluoroscopy and later test features. The prototype API still accepts the original field set for compatibility. [UCI Heart Disease dataset](https://archive.ics.uci.edu/dataset/45/heart+disease)

| Evaluation | Records | ROC-AUC (95% bootstrap interval) | Brier score | Mean predicted probability | Observed positive fraction |
| --- | ---: | ---: | ---: | ---: | ---: |
| Cleveland, five-fold out-of-fold | 303 | 0.841 (0.791–0.884) | 0.160 | 46.0% | 45.9% |
| Hungary, site holdout | 293 | 0.835 (0.786–0.881) | 0.153 | 38.8% | 35.8% |
| Switzerland, site holdout | 123 | 0.764 (0.564–0.914) | 0.157 | 67.3% | 93.5% |
| VA Long Beach, site holdout | 200 | 0.684 (0.598–0.763) | 0.186 | 70.0% | 74.5% |

The fixed training configuration uses fold-local preprocessing for Cleveland and keeps all three other sites out of fitting. The Hungary evaluation excludes one exact training-feature match. All 123 Swiss rows lack usable cholesterol, and only eight are negative. The average prediction there falls 26.2 percentage points below the observed positive fraction.

Intervals resample cases within each outcome class 1,000 times using fixed predictions. They describe within-cohort sampling variability and exclude uncertainty from retraining and site selection. The report omits intervals for groups with fewer than five cases in either outcome class. For example, the Swiss subgroup with sex coded 0 has only positive outcomes, and the corresponding VA subgroup has six records. These results do not support subgroup equivalence claims.

Run `python -m ai.train_heart_benchmark --report-only` to regenerate the [metrics](../../ai/models/heart_disease_benchmark_metrics.json) with source hashes, subgroup results, confusion matrices, and calibration bins. Each bin includes its record count, mean prediction, and observed positive fraction. The 0.5 cutoff is a benchmark convention. This evaluation completes the research benchmark. Clinical validation requires an approved intended-use cohort and prespecified acceptance criteria.

## Phase 5 exercise-test extension

This experiment adds three measurements from the same records: maximum exercise heart rate, exercise-induced angina, and exercise-related ST depression. Both pipelines use the same 303 Cleveland rows and the same logistic regression configuration. The routed model uses the seven-input baseline when any of the exercise measurements is missing or invalid. The experiment uses structured measurements from exercise testing. Raw ECG waveforms and chest images would require patient-matched data with the same outcome. [UCI Heart Disease dataset](https://archive.ics.uci.edu/dataset/45/heart+disease)

| Held-out site | Exercise / fallback rows | All-row ROC-AUC, baseline → routed | Complete-row ROC-AUC, baseline → combined | All-row Brier score, baseline → routed |
| --- | ---: | ---: | ---: | ---: |
| Hungary | 292 / 1 | 0.835 → 0.877 | 0.834 → 0.877 | 0.153 → 0.134 |
| Switzerland | 117 / 6 | 0.764 → 0.747 | 0.759 → 0.743 | 0.157 → 0.162 |
| VA Long Beach | 144 / 56 | 0.684 → 0.745 | 0.629 → 0.720 | 0.186 → 0.165 |

The point estimates improved in Hungary and VA Long Beach and declined in Switzerland. These comparisons are exploratory and the separate model intervals do not quantify the uncertainty of the paired differences. The complete-row comparison uses the same records for both models. The all-row comparison measures the effect of routing under each site's observed missingness. The script verifies that missing exercise data reproduces the baseline prediction exactly, including when all exercise measurements are masked.

Run `python -m ai.evaluate_heart_exercise` to regenerate the [exercise benchmark metrics](../../ai/models/heart_exercise_benchmark_metrics.json). The served demo continues to use the seven-input baseline.

## Version 1 audit reproduction on 27 November 2026

Running `python audit_heart_disease.py` against the checked-in artifact and the public Cleveland benchmark reproduced the following findings. [UCI Heart Disease dataset](https://archive.ics.uci.edu/dataset/45/heart+disease)

| Check | Result |
|---|---|
| Duplicate feature rows and exact overlap in the recreated split | 0 |
| Saved order versus fitted imputer order | Different |
| Fitted scaler sample count | 606 for a 303-row benchmark |
| Preprocessing statistics in fitted order | The imputer medians and scaler means and scales match preprocessing of the full benchmark |
| Saved artifact evaluated in the declared order | AUC 0.7409, Brier score 0.3233, 303 of 303 predictions positive at the default threshold |
| Fixed-pipeline internal stratified five-fold cross-validation | AUC mean 0.8832, fold standard deviation 0.0222 |

The earlier audit compared the preprocessing arrays in different feature orders. It also called the cross-validation nested, although it ran a fixed pipeline with a single five-fold split. The corrected checks supersede those conclusions. The fitted statistics are consistent with full-cohort preprocessing, and the scaler sample count calls for a training-provenance review.

The candidate remains unvalidated. For the intended assessment time, confirm that every predictor is available before the outcome is determined. In particular, UCI defines `ca` from fluoroscopy and `num` from angiographic disease status. Their shared measurement context makes feature timing material. [UCI variable documentation](https://www.archive.ics.uci.edu/dataset/45/heart%20disease)

Phase 4 still requires a clinically agreed target and assessment point, a clean retraining record, an approved independent cohort, and acceptance criteria agreed before evaluation. The benchmark above supports an internal audit of the current artifact.

## Model Information
- **Model**: Heart Disease Risk Classifier
- **Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Training Date**: 2025
- **Dataset**: UCI Cleveland Heart Disease Dataset (n=303, real data)
- **Status**: **UNVALIDATED - Audit Required**

## Audit Findings (2025-08-15)
| Check | Result |
|-------|--------|
| Duplicate records | None found |
| Target leakage (feature correlations) | No perfect predictors; max |r| = 0.53 (thal) |
| Train/test feature overlap | None |
| Preprocessing fit on full data | Aligned statistics match the full benchmark. See the 2026 reproduction. |
| Internal five-fold CV AUC | **0.88 ± 0.02** |
| Saved model on full dataset AUC | **0.74** (predicts ALL as class 1) |
| Saved model test metrics (artifact) | AUC=0.99, Acc=0.93, F1=0.93 |

**CRITICAL DISCREPANCY**: The saved model artifact reports AUC=0.99 but fixed-pipeline cross-validation gives 0.88 and the artifact itself predicts only class 1 on full data (AUC=0.74). This suggests:
- The original test-set evaluation may have had leakage (feature selection, threshold tuning on test set)
- The saved model may not be the same as the one evaluated
- The 0.99 AUC is **not reproducible** and must be treated as suspect

## Internal Stratified Five-Fold Cross-Validation
| Metric | Mean ± Std |
|--------|------------|
| ROC-AUC | **0.88 ± 0.02** |
| Accuracy | 0.81 ± 0.02 |
| F1 Score | 0.79 ± 0.03 |
| Precision | 0.82 ± 0.05 |
| Recall | 0.77 ± 0.07 |

## Saved Model Artifact Evaluation (Full Dataset, n=303)
| Metric | Value |
|--------|-------|
| ROC-AUC | 0.74 |
| Accuracy | 0.46 |
| F1 Score | 0.63 |

### Confusion Matrix (Full Dataset)
| | Predicted 0 | Predicted 1 |
|---|---|---|
| **Actual 0** | 0 | 164 |
| **Actual 1** | 0 | 139 |

**The saved model predicts ONLY class 1 (disease) - complete failure on negative class**

## Operating Threshold
- **Default**: 0.5 (probability threshold)
- **Model appears miscalibrated** - outputs near-1.0 for all samples

## Calibration
- **Brier score**: 0.3233 on the Cleveland benchmark in the declared input order
- **Model requires recalibration** before any threshold selection

## Historical SHAP summary (pending reproduction)
- **Top 5 Features by Mean |SHAP|**:
  1. `thal` (thalassemia) - mean |SHAP| ≈ 0.30
  2. `cp` (chest pain type) - mean |SHAP| ≈ 0.25
  3. `ca` (major vessels) - mean |SHAP| ≈ 0.22
  4. `oldpeak` (ST depression) - mean |SHAP| ≈ 0.18
  5. `thalach` (max heart rate) - mean |SHAP| ≈ 0.14

- **Directionality** (consistent with clinical knowledge):
  - `thal` = 3 (unknown/reversible) → increases risk
  - `cp` = 3 (asymptomatic) → increases risk
  - `ca` ≥ 2 → increases risk
  - `oldpeak` > 2 → increases risk
  - `thalach` < 130 → increases risk

## Historical subgroup estimates (pending reproduction)
| Subgroup | n | ROC-AUC (mean) |
|----------|---|----------------|
| Male | 207 | 0.87 |
| Female | 96 | 0.90 |
| Age < 55 | 98 | 0.85 |
| Age ≥ 55 | 205 | 0.89 |

## Limitations
1. **AUC discrepancy**: Reported 0.99, internal five-fold CV 0.88, and saved artifact 0.74
2. **Saved artifact broken**: Predicts only positive class
3. **No external validation** - Only internal splits on 1988 data
4. **Population bias** - 1988 Cleveland Clinic cohort (primarily Caucasian, referral bias)
5. **Target binarization** - Original 5-class severity collapsed to binary
6. **Missing modern biomarkers** - No troponin, BNP, CT angiography
7. **Small sample** - n=303 limits reliability

## Recommendations
1. **DO NOT DEPLOY** current saved artifact - it is broken
2. **Retrain with proper nested CV** and save a valid model
3. **External validation** required before any clinical consideration
4. **Recalibration** on target population essential
5. **Prospective study** needed to assess clinical utility
6. Report the fixed-pipeline estimate of 0.88 with its scope as an internal benchmark. Report independent performance only after external evaluation.

---
*Initial audit conducted in August 2025. Reproduction and corrections recorded in November 2026.*
