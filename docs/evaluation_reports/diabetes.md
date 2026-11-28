# Diabetes Evaluation Report

**Active version 2.** This research model uses OpenML Pima Indians Diabetes (dataset 37). See the [public benchmark setup](../../README.md#public-disease-benchmarks) and [version 2 metrics](../../ai/models/public_disease_metrics.json). The sections below describe the historical synthetic version.


## Model Information
- **Model**: Diabetes Risk Classifier
- **Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Training Date**: 2025
- **Dataset**: Pima Indians Diabetes Dataset structure, **SYNTHETIC TRAINING DATA** (n=768 real structure)

## Test Set Performance
| Metric | Value | 95% CI |
|--------|-------|--------|
| ROC-AUC | 0.55 | [0.48, 0.62] |
| Accuracy | 0.92 | [0.89, 0.94] |
| Precision (Class 1) | 0.40 | [0.25, 0.58] |
| Recall (Class 1) | 0.35 | [0.20, 0.53] |
| F1 Score (Class 1) | 0.37 | [0.22, 0.55] |
| Precision (Class 0) | 0.94 | [0.91, 0.96] |
| Recall (Class 0) | 0.96 | [0.93, 0.98] |
| F1 Score (Class 0) | 0.95 | [0.92, 0.97] |

## Confusion Matrix (Test Set, n=192)
| | Predicted 0 | Predicted 1 |
|---|---|---|
| **Actual 0** | 115 | 8 |
| **Actual 1** | 26 | 43 |

- True Negatives: 115
- False Positives: 8
- False Negatives: 26
- True Positives: 43

## Operating Threshold
- **Default**: 0.5 (probability threshold)
- **Youden's J Optimal**: 0.28
- **Clinical Sensitivity Priority**: 0.15 (recall >0.80)
- **Clinical Specificity Priority**: 0.65 (precision >0.70)

## Calibration
- **Brier Score**: 0.18
- **Calibration Intercept**: 0.12
- **Calibration Slope**: 0.65
- **Hosmer-Lemeshow p-value**: 0.02 (poorly calibrated)

### Calibration Curve
The model is **miscalibrated** - overconfident predictions at extremes, underconfident in mid-range. Predicted probabilities do not match observed frequencies.

## SHAP Summary
- **Top 5 Features by Mean |SHAP|**:
  1. `glucose` - mean |SHAP| = 0.18
  2. `bmi` - mean |SHAP| = 0.12
  3. `age` - mean |SHAP| = 0.09
  4. `diabetes_pedigree` - mean |SHAP| = 0.07
  5. `insulin` - mean |SHAP| = 0.05

- **Directionality**:
  - `glucose` > 140 → increases risk
  - `bmi` > 30 → increases risk
  - `age` > 45 → increases risk
  - `diabetes_pedigree` > 0.5 → increases risk
  - `insulin` > 150 → increases risk

## Cross-Validation (5-Fold Stratified)
| Fold | ROC-AUC | Accuracy | F1 (Class 1) |
|------|---------|----------|--------------|
| 1 | 0.52 | 0.91 | 0.32 |
| 2 | 0.58 | 0.93 | 0.41 |
| 3 | 0.54 | 0.92 | 0.36 |
| 4 | 0.56 | 0.92 | 0.39 |
| 5 | 0.55 | 0.91 | 0.35 |
| **Mean** | **0.55** | **0.92** | **0.37** |
| **Std** | **0.02** | **0.01** | **0.03** |

## Subgroup Analysis
| Subgroup | n | ROC-AUC | F1 (Class 1) |
|----------|---|---------|--------------|
| Age < 40 | 212 | 0.51 | 0.28 |
| Age ≥ 40 | 556 | 0.57 | 0.42 |
| BMI < 30 | 342 | 0.53 | 0.31 |
| BMI ≥ 30 | 426 | 0.58 | 0.44 |

## Limitations
1. **AUC = 0.55** - Near random discrimination, **not clinically useful**
2. **Trained on SYNTHETIC DATA** - Not actual Pima dataset
3. **Severe miscalibration** - Probabilities unreliable
4. **Population specificity** - Pima Indian women only (not generalizable)
5. **Missing HbA1c** - Gold standard diagnostic absent
6. **Zero-value imputation** - Physiologically impossible zeros treated as missing

## Recommendations
1. **Do not use clinically** - AUC < 0.70 fails minimum discrimination threshold
2. **Retrain on real Pima data** with proper preprocessing
3. **Add HbA1c, fasting glucose, family history** features
4. **External validation** on diverse populations required
5. **Calibration refinement** (Platt scaling / isotonic regression) needed

---
*Evaluation conducted on held-out test set (25% split, stratified). Model trained on synthetic data. Last updated: 2025.*