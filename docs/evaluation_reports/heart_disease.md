# Heart Disease Evaluation Report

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
| Preprocessing fit on full data | **No** - imputer/scaler stats differ from full dataset |
| Nested CV (5x5 stratified) AUC | **0.88 ± 0.02** |
| Saved model on full dataset AUC | **0.74** (predicts ALL as class 1) |
| Saved model test metrics (artifact) | AUC=0.99, Acc=0.93, F1=0.93 |

**CRITICAL DISCREPANCY**: The saved model artifact reports AUC=0.99 but nested CV gives 0.88 and the artifact itself predicts only class 1 on full data (AUC=0.74). This suggests:
- The original test-set evaluation may have had leakage (feature selection, threshold tuning on test set)
- The saved model may not be the same as the one evaluated
- The 0.99 AUC is **not reproducible** and must be treated as suspect

## Nested Cross-Validation (5x5 Stratified) - UNBIASED ESTIMATE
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
- **Brier Score**: Not reliable (model outputs ~1.0 for all)
- **Model requires recalibration** before any threshold selection

## SHAP Summary (from nested CV folds)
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

## Subgroup Analysis (Nested CV)
| Subgroup | n | ROC-AUC (mean) |
|----------|---|----------------|
| Male | 207 | 0.87 |
| Female | 96 | 0.90 |
| Age < 55 | 98 | 0.85 |
| Age ≥ 55 | 205 | 0.89 |

## Limitations
1. **AUC discrepancy**: Reported 0.99 vs nested CV 0.88 vs artifact 0.74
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
6. **Do not claim AUC=0.99** - use nested CV estimate (0.88) with wide CI

---
*Audit conducted 2025-08-15. Nested CV (5x5 stratified) is the unbiased performance estimate. Last updated: 2025.*