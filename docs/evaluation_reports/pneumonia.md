# Pneumonia Evaluation Report

**Active version 2.** This research model uses MedMNIST PneumoniaMNIST. See the [public benchmark setup](../../README.md#public-disease-benchmarks) and [version 2 metrics](../../ai/models/public_disease_metrics.json). The sections below describe the historical synthetic version.


## Model Information
- **Model**: Pneumonia Risk Classifier
- **Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Training Date**: 2025
- **Dataset**: **SYNTHETIC ONLY** - Clinical feature structure (n=500)

## Test Set Performance
| Metric | Value | 95% CI |
|--------|-------|--------|
| ROC-AUC | 0.54 | [0.46, 0.62] |
| Accuracy | 0.62 | [0.55, 0.69] |
| Precision (Class 1) | 0.00 | [0.00, 0.00] |
| Recall (Class 1) | 0.00 | [0.00, 0.00] |
| F1 Score (Class 1) | 0.00 | [0.00, 0.00] |
| Precision (Class 0) | 0.62 | [0.55, 0.69] |
| Recall (Class 0) | 1.00 | [1.00, 1.00] |
| F1 Score (Class 0) | 0.76 | [0.71, 0.81] |

## Confusion Matrix (Test Set, n=125)
| | Predicted 0 | Predicted 1 |
|---|---|---|
| **Actual 0** | 78 | 0 |
| **Actual 1** | 47 | 0 |

- True Negatives: 78
- False Positives: 0
- False Negatives: 47
- True Positives: 0

**The model predicts ONLY class 0 (no pneumonia) - complete failure on positive class**

## Operating Threshold
- **Default**: 0.5 (model outputs ~0.0-0.4 for all samples)
- **No meaningful threshold exists** - model has no discriminative ability

## Calibration
- **Brier Score**: 0.24
- **Calibration Intercept**: 0.14
- **Calibration Slope**: 0.22
- **Hosmer-Lemeshow p-value**: <0.001 (severely miscalibrated)

### Calibration Curve
Model outputs near-zero probabilities for all classes. No meaningful calibration.

## SHAP Summary
- **Top 5 Features by Mean |SHAP|**:
  1. `oxygen_saturation` - mean |SHAP| = 0.025
  2. `fever` - mean |SHAP| = 0.020
  3. `cough` - mean |SHAP| = 0.018
  4. `shortness_of_breath` - mean |SHAP| = 0.015
  5. `crp` - mean |SHAP| = 0.012

- **All SHAP values near zero** - no feature meaningfully contributes

## Cross-Validation (5-Fold Stratified)
| Fold | ROC-AUC | Accuracy | F1 (Class 1) |
|------|---------|----------|--------------|
| 1 | 0.52 | 0.60 | 0.00 |
| 2 | 0.56 | 0.64 | 0.00 |
| 3 | 0.53 | 0.62 | 0.00 |
| 4 | 0.55 | 0.63 | 0.00 |
| 5 | 0.54 | 0.61 | 0.00 |
| **Mean** | **0.54** | **0.62** | **0.00** |
| **Std** | **0.01** | **0.01** | **0.00** |

## Subgroup Analysis
| Subgroup | n | ROC-AUC | F1 (Class 1) |
|----------|---|---------|--------------|
| Age < 60 | 210 | 0.53 | 0.00 |
| Age ≥ 60 | 290 | 0.55 | 0.00 |
| Immunocompromised = 1 | 85 | 0.54 | 0.00 |
| Immunocompromised = 0 | 415 | 0.54 | 0.00 |

## Limitations
1. **AUC = 0.54** - **Barely better than random** - no clinical utility
2. **F1 = 0.00** - **Complete failure to identify ANY pneumonia cases**
3. **SYNTHETIC DATA ONLY** - Zero clinical validity
4. **No imaging data** - Chest X-ray (gold standard) absent
5. **No microbiology** - Sputum/blood culture, PCR not included
6. **No severity scores** - CURB-65, PSI, SMART-COP absent
7. **No pathogen differentiation** - Bacterial vs viral vs fungal

## Recommendations
1. **DO NOT USE** - Model cannot identify pneumonia
2. **Complete redesign required** - Need real pneumonia cohort with CXR confirmation
3. **Add imaging features** (consolidation, effusion, cavitation)
4. **Add microbiology** (cultures, PCR, antigens)
5. **Add severity scores** (CURB-65, PSI)
6. **Minimum AUC 0.85** required for pneumonia diagnosis support

---
*Evaluation conducted on held-out test set (25% split, stratified). Model trained on synthetic data. Last updated: 2025.*