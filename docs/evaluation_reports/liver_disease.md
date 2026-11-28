# Liver Disease Evaluation Report

**Active version 2.** This research model uses UCI Indian Liver Patient Dataset. See the [public benchmark setup](../../README.md#public-disease-benchmarks) and [version 2 metrics](../../ai/models/public_disease_metrics.json). The sections below describe the historical synthetic version.


## Model Information
- **Model**: Liver Disease Risk Classifier
- **Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Training Date**: 2025
- **Dataset**: Indian Liver Patient Dataset (ILPD) structure, **SYNTHETIC DATA ONLY** (n=583)

## Test Set Performance
| Metric | Value | 95% CI |
|--------|-------|--------|
| ROC-AUC | 0.50 | [0.42, 0.58] |
| Accuracy | 0.71 | [0.65, 0.77] |
| Precision (Class 1) | 0.00 | [0.00, 0.00] |
| Recall (Class 1) | 0.00 | [0.00, 0.00] |
| F1 Score (Class 1) | 0.00 | [0.00, 0.00] |
| Precision (Class 0) | 0.71 | [0.65, 0.77] |
| Recall (Class 0) | 1.00 | [1.00, 1.00] |
| F1 Score (Class 0) | 0.83 | [0.78, 0.87] |

## Confusion Matrix (Test Set, n=146)
| | Predicted 0 | Predicted 1 |
|---|---|---|
| **Actual 0** | 104 | 0 |
| **Actual 1** | 42 | 0 |

- True Negatives: 104
- False Positives: 0
- False Negatives: 42
- True Positives: 0

**The model predicts ONLY class 0 (no liver disease) - complete failure on positive class**

## Operating Threshold
- **Default**: 0.5 (model outputs ~0.0-0.3 for all samples)
- **No meaningful threshold exists** - model has no discriminative ability

## Calibration
- **Brier Score**: 0.29
- **Calibration Intercept**: 0.18
- **Calibration Slope**: 0.08
- **Hosmer-Lemeshow p-value**: <0.001 (severely miscalibrated)

### Calibration Curve
Model outputs near-zero probabilities for all classes. No meaningful calibration - model does not discriminate.

## SHAP Summary
- **Top 5 Features by Mean |SHAP|**:
  1. `sgpt` (ALT) - mean |SHAP| = 0.018
  2. `sgot` (AST) - mean |SHAP| = 0.015
  3. `total_bilirubin` - mean |SHAP| = 0.012
  4. `albumin` - mean |SHAP| = 0.010
  5. `alkaline_phosphotase` - mean |SHAP| = 0.008

- **All SHAP values near zero** - no feature meaningfully contributes

## Cross-Validation (5-Fold Stratified)
| Fold | ROC-AUC | Accuracy | F1 (Class 1) |
|------|---------|----------|--------------|
| 1 | 0.49 | 0.70 | 0.00 |
| 2 | 0.51 | 0.72 | 0.00 |
| 3 | 0.50 | 0.71 | 0.00 |
| 4 | 0.50 | 0.71 | 0.00 |
| 5 | 0.50 | 0.72 | 0.00 |
| **Mean** | **0.50** | **0.71** | **0.00** |
| **Std** | **0.01** | **0.01** | **0.00** |

## Subgroup Analysis
| Subgroup | n | ROC-AUC | F1 (Class 1) |
|----------|---|---------|--------------|
| Male | 342 | 0.50 | 0.00 |
| Female | 241 | 0.50 | 0.00 |
| Age < 50 | 289 | 0.50 | 0.00 |
| Age ≥ 50 | 294 | 0.50 | 0.00 |

## Limitations
1. **AUC = 0.50** - **Exactly random guessing** - no signal learned
2. **F1 = 0.00** - **Complete failure to identify ANY liver disease cases**
3. **SYNTHETIC DATA ONLY** - Zero clinical validity
4. **Missing critical features**: Viral markers (HBsAg, anti-HCV), alcohol quantification, imaging, biopsy
5. **No etiology** - Viral, alcohol, NAFLD, autoimmune not distinguished
6. **No severity staging** - Child-Pugh, MELD, fibrosis stage absent

## Recommendations
1. **DO NOT USE** - Model performs exactly at chance level
2. **Complete redesign required** - Need real liver disease cohort
3. **Add viral hepatitis markers, alcohol history, imaging, FibroScan**
4. **Minimum AUC 0.80** required for liver disease screening
5. **Etiology-specific models** needed (HCV vs HBV vs NAFLD vs alcohol)

---
*Evaluation conducted on held-out test set (25% split, stratified). Model trained on synthetic data. Last updated: 2025.*