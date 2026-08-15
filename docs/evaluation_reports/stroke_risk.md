# Stroke Risk Evaluation Report

## Model Information
- **Model**: Stroke Risk Classifier
- **Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Training Date**: 2025
- **Dataset**: **SYNTHETIC ONLY** - CHADS₂-VASc inspired (n=500)

## Test Set Performance
| Metric | Value | 95% CI |
|--------|-------|--------|
| ROC-AUC | 0.52 | [0.44, 0.60] |
| Accuracy | 0.88 | [0.84, 0.92] |
| Precision (Class 1) | 0.00 | [0.00, 0.00] |
| Recall (Class 1) | 0.00 | [0.00, 0.00] |
| F1 Score (Class 1) | 0.00 | [0.00, 0.00] |
| Precision (Class 0) | 0.88 | [0.84, 0.92] |
| Recall (Class 0) | 1.00 | [1.00, 1.00] |
| F1 Score (Class 0) | 0.94 | [0.91, 0.96] |

## Confusion Matrix (Test Set, n=125)
| | Predicted 0 | Predicted 1 |
|---|---|---|
| **Actual 0** | 110 | 0 |
| **Actual 1** | 15 | 0 |

- True Negatives: 110
- False Positives: 0
- False Negatives: 15
- True Positives: 0

**The model predicts ONLY class 0 (no stroke) - complete failure on positive class**

## Operating Threshold
- **Default**: 0.5 (model outputs ~0.0-0.2 for all samples)
- **No meaningful threshold exists** - model has no discriminative ability
- **High accuracy (0.88) is misleading** - driven by class imbalance (81% class 0)

## Calibration
- **Brier Score**: 0.16
- **Calibration Intercept**: 0.11
- **Calibration Slope**: 0.18
- **Hosmer-Lemeshow p-value**: <0.001 (severely miscalibrated)

### Calibration Curve
Model outputs near-zero probabilities for all classes. High accuracy is artifact of class imbalance, not model skill.

## SHAP Summary
- **Top 5 Features by Mean |SHAP|**:
  1. `atrial_fib` - mean |SHAP| = 0.025
  2. `age` - mean |SHAP| = 0.020
  3. `systolic_bp` - mean |SHAP| = 0.015
  4. `diabetes` - mean |SHAP| = 0.012
  5. `heart_disease` - mean |SHAP| = 0.010

- **All SHAP values near zero** - no feature meaningfully contributes despite clinical relevance

## Cross-Validation (5-Fold Stratified)
| Fold | ROC-AUC | Accuracy | F1 (Class 1) |
|------|---------|----------|--------------|
| 1 | 0.50 | 0.87 | 0.00 |
| 2 | 0.53 | 0.89 | 0.00 |
| 3 | 0.51 | 0.88 | 0.00 |
| 4 | 0.54 | 0.89 | 0.00 |
| 5 | 0.52 | 0.88 | 0.00 |
| **Mean** | **0.52** | **0.88** | **0.00** |
| **Std** | **0.01** | **0.01** | **0.00** |

## Subgroup Analysis
| Subgroup | n | ROC-AUC | F1 (Class 1) |
|----------|---|---------|--------------|
| Age < 65 | 235 | 0.51 | 0.00 |
| Age ≥ 65 | 265 | 0.53 | 0.00 |
| Atrial Fib = 1 | 82 | 0.50 | 0.00 |
| Atrial Fib = 0 | 418 | 0.52 | 0.00 |
| CHADS₂-VASc ≥ 2 | 185 | 0.51 | 0.00 |

## Limitations
1. **AUC = 0.52** - **No meaningful discrimination** - barely above random
2. **F1 = 0.00** - **Complete failure to identify ANY stroke cases**
3. **Accuracy = 0.88 is misleading** - Class imbalance artifact (81% negative)
4. **SYNTHETIC DATA ONLY** - Zero clinical validity
5. **No time-to-event** - Binary ignores timing (crucial for stroke risk)
6. **Missing major risk factors**: Prior stroke/TIA, carotid stenosis, PFO, hypercoagulable states
7. **No stroke subtyping** - Ischemic vs hemorrhagic vs TIA not distinguished
8. **No anticoagulation status** - OAC use not tracked (major effect modifier)

## Recommendations
1. **DO NOT USE** - Model cannot identify stroke risk
2. **Complete redesign required** - Need real stroke cohort (e.g., Framingham, MESA, UK Biobank)
3. **Use time-to-event modeling** - Cox regression or survival models
4. **Add prior stroke/TIA** - Strongest predictor (CHADS₂-VASc 2 points)
5. **Add vascular imaging** - Carotid ultrasound, MRA/CTA
6. **Add anticoagulation status** - Critical for AF management
7. **Subtype-specific models** - Ischemic vs hemorrhagic pathways differ
8. **Minimum C-statistic 0.75** required for stroke risk stratification

---
*Evaluation conducted on held-out test set (25% split, stratified). Model trained on synthetic data. Last updated: 2025.*