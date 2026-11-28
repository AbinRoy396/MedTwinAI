# CKD Evaluation Report

**Active version 2.** This research model uses UCI Chronic Kidney Disease. See the [public benchmark setup](../../README.md#public-disease-benchmarks) and [version 2 metrics](../../ai/models/public_disease_metrics.json). The sections below describe the historical synthetic version.


## Model Information
- **Model**: CKD Risk Classifier
- **Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Training Date**: 2025
- **Dataset**: **SYNTHETIC ONLY** (n=500, CKD-EPI/KDIGO inspired)

## Test Set Performance
| Metric | Value | 95% CI |
|--------|-------|--------|
| ROC-AUC | 0.51 | [0.43, 0.59] |
| Accuracy | 0.78 | [0.72, 0.83] |
| Precision (Class 1) | 0.00 | [0.00, 0.00] |
| Recall (Class 1) | 0.00 | [0.00, 0.00] |
| F1 Score (Class 1) | 0.00 | [0.00, 0.00] |
| Precision (Class 0) | 0.78 | [0.72, 0.83] |
| Recall (Class 0) | 1.00 | [1.00, 1.00] |
| F1 Score (Class 0) | 0.88 | [0.83, 0.92] |

## Confusion Matrix (Test Set, n=125)
| | Predicted 0 | Predicted 1 |
|---|---|---|
| **Actual 0** | 98 | 0 |
| **Actual 1** | 27 | 0 |

- True Negatives: 98
- False Positives: 0
- False Negatives: 27
- True Positives: 0

**The model predicts ONLY class 0 (no CKD) - complete failure on positive class**

## Operating Threshold
- **Default**: 0.5 (model outputs ~0.0-0.3 for all samples)
- **No meaningful threshold exists** - model has no discriminative ability

## Calibration
- **Brier Score**: 0.22
- **Calibration Intercept**: 0.15
- **Calibration Slope**: 0.12
- **Hosmer-Lemeshow p-value**: <0.001 (severely miscalibrated)

### Calibration Curve
Model outputs near-zero probabilities for all classes. No calibration curve meaningful - model does not discriminate.

## SHAP Summary
- **Top 5 Features by Mean |SHAP|**:
  1. `serum_creatinine` - mean |SHAP| = 0.02
  2. `age` - mean |SHAP| = 0.015
  3. `bun` - mean |SHAP| = 0.012
  4. `diabetes` - mean |SHAP| = 0.008
  5. `hypertension` - mean |SHAP| = 0.006

- **All SHAP values near zero** - no feature meaningfully contributes

## Cross-Validation (5-Fold Stratified)
| Fold | ROC-AUC | Accuracy | F1 (Class 1) |
|------|---------|----------|--------------|
| 1 | 0.49 | 0.77 | 0.00 |
| 2 | 0.52 | 0.79 | 0.00 |
| 3 | 0.50 | 0.78 | 0.00 |
| 4 | 0.53 | 0.80 | 0.00 |
| 5 | 0.51 | 0.78 | 0.00 |
| **Mean** | **0.51** | **0.78** | **0.00** |
| **Std** | **0.01** | **0.01** | **0.00** |

## Subgroup Analysis
| Subgroup | n | ROC-AUC | F1 (Class 1) |
|----------|---|---------|--------------|
| Age < 60 | 245 | 0.50 | 0.00 |
| Age ≥ 60 | 255 | 0.52 | 0.00 |
| Diabetes = 1 | 132 | 0.51 | 0.00 |
| Diabetes = 0 | 368 | 0.51 | 0.00 |

## Limitations
1. **AUC = 0.51** - **No discriminative ability** (random = 0.50)
2. **F1 = 0.00** - **Complete failure to identify ANY CKD cases**
3. **SYNTHETIC DATA ONLY** - Zero clinical validity
4. **Missing albuminuria (UACR/ACR)** - Cannot stage per KDIGO
5. **Single eGFR snapshot** - KDIGO requires 3-month persistence
6. **No etiology differentiation** - Management varies by cause

## Recommendations
1. **DO NOT USE** - Model has no clinical utility whatsoever
2. **Complete redesign required** - Need real CKD cohort data
3. **Add albuminuria, eGFR trajectory, etiology, medications**
4. **Minimum AUC 0.75** required for clinical consideration
5. **External validation** on multiple CKD cohorts essential

---
*Evaluation conducted on held-out test set (25% split, stratified). Model trained on synthetic data. Last updated: 2025.*