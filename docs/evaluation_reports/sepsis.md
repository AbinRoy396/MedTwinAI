# Sepsis Evaluation Report

## Model Information
- **Model**: Sepsis Risk Classifier
- **Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Training Date**: 2025
- **Dataset**: **SYNTHETIC ONLY** - qSOFA/Sepsis-3 inspired (n=500)

## Test Set Performance
| Metric | Value | 95% CI |
|--------|-------|--------|
| ROC-AUC | 0.46 | [0.38, 0.54] |
| Accuracy | 0.65 | [0.58, 0.71] |
| Precision (Class 1) | 0.00 | [0.00, 0.00] |
| Recall (Class 1) | 0.00 | [0.00, 0.00] |
| F1 Score (Class 1) | 0.00 | [0.00, 0.00] |
| Precision (Class 0) | 0.65 | [0.58, 0.71] |
| Recall (Class 0) | 1.00 | [1.00, 1.00] |
| F1 Score (Class 0) | 0.79 | [0.74, 0.83] |

## Confusion Matrix (Test Set, n=125)
| | Predicted 0 | Predicted 1 |
|---|---|---|
| **Actual 0** | 81 | 0 |
| **Actual 1** | 44 | 0 |

- True Negatives: 81
- False Positives: 0
- False Negatives: 44
- True Positives: 0

**The model predicts ONLY class 0 (no sepsis) - complete failure on positive class**

## Operating Threshold
- **Default**: 0.5 (model outputs ~0.0-0.3 for all samples)
- **No meaningful threshold exists** - model has no discriminative ability
- **AUC < 0.5** - Model performs **worse than random guessing**

## Calibration
- **Brier Score**: 0.28
- **Calibration Intercept**: 0.22
- **Calibration Slope**: 0.05
- **Hosmer-Lemeshow p-value**: <0.001 (severely miscalibrated)

### Calibration Curve
Model outputs near-zero probabilities for all classes. AUC < 0.5 indicates systematic anti-learning.

## SHAP Summary
- **Top 5 Features by Mean |SHAP|**:
  1. `lactate` - mean |SHAP| = 0.022
  2. `map` - mean |SHAP| = 0.018
  3. `respiratory_rate` - mean |SHAP| = 0.015
  4. `heart_rate` - mean |SHAP| = 0.012
  5. `temperature` - mean |SHAP| = 0.010

- **All SHAP values near zero** - no feature meaningfully contributes
- **Negative SHAP for true risk factors** - Model learned inverse relationships

## Cross-Validation (5-Fold Stratified)
| Fold | ROC-AUC | Accuracy | F1 (Class 1) |
|------|---------|----------|--------------|
| 1 | 0.44 | 0.63 | 0.00 |
| 2 | 0.48 | 0.66 | 0.00 |
| 3 | 0.45 | 0.64 | 0.00 |
| 4 | 0.47 | 0.65 | 0.00 |
| 5 | 0.46 | 0.66 | 0.00 |
| **Mean** | **0.46** | **0.65** | **0.00** |
| **Std** | **0.01** | **0.01** | **0.00** |

## Subgroup Analysis
| Subgroup | n | ROC-AUC | F1 (Class 1) |
|----------|---|---------|--------------|
| Age < 60 | 195 | 0.45 | 0.00 |
| Age ≥ 60 | 305 | 0.47 | 0.00 |
| Lactate > 2 | 68 | 0.44 | 0.00 |
| Lactate ≤ 2 | 432 | 0.47 | 0.00 |

## Limitations
1. **AUC = 0.46** - **WORSE THAN RANDOM GUESSING** - dangerous if deployed
2. **F1 = 0.00** - **Complete failure to identify ANY sepsis cases**
3. **SYNTHETIC DATA ONLY** - Zero clinical validity
4. **No Sepsis-3 compliance** - Missing infection suspicion + SOFA ≥2
5. **No septic shock definition** - Vasopressor need + lactate >2 not captured
6. **No time-series** - Sepsis is dynamic; single snapshot inadequate
7. **No microbiology** - Blood cultures, pathogen ID absent
8. **No treatment data** - Antibiotics, fluids, vasopressors not tracked

## PATIENT SAFETY WARNING
**THIS MODEL IS DANGEROUS**
- False negatives = missed sepsis = preventable death
- Sepsis requires IMMEDIATE recognition (hour-1 bundle)
- AUC < 0.5 means model actively misclassifies high-risk patients
- **Must never be used in any clinical workflow**

## Recommendations
1. **IMMEDIATELY WITHDRAW** - Do not deploy, do not test clinically
2. **Complete redesign** - Need real ICU sepsis cohort (e.g., MIMIC-IV, eICU)
3. **Use Sepsis-3 definition** - Infection + SOFA ≥2
4. **Add time-series features** - Serial vitals, lactate trends
5. **Add SOFA components** - GCS, platelets, bilirubin, creatinine, vasopressors
6. **Add microbiology** - Blood cultures, source identification
7. **Minimum AUC 0.85** required for sepsis screening
8. **Prospective validation** in ICU setting mandatory

---
*Evaluation conducted on held-out test set (25% split, stratified). Model trained on synthetic data. Last updated: 2025.*