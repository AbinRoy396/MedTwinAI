# Liver Disease Model Card

**Active registry status:** Unvalidated public benchmark (`candidate_unvalidated`). Clinical uncertainty is unestimated.

**Active version 3.0.** This research model uses UCI Indian Liver Patient Dataset. See the [public benchmark setup](../../README.md#public-disease-benchmarks), [current evaluation report](../evaluation_reports/liver_disease.md), and [metrics](../../ai/models/public_disease_metrics.json). The sections below describe the historical synthetic version.


## Model Overview
- **Model Name**: Liver Disease Risk Classifier
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Date Trained**: 2025
- **Data Source**: SYNTHETIC (Indian Liver Patient Dataset structure, synthetic demo data)

## Dataset
- **Source**: Indian Liver Patient Dataset (ILPD) structure - SYNTHETIC DATA
- **Samples**: 583 (synthetic)
- **Features**: 10 clinical/lab features
- **Target**: Binary (1=liver disease, 2=no disease)
- **Class Distribution**: ~29% liver disease
- **License**: Synthetic demo - no clinical validity

## Features (in model order)
1. `age` - Age in years
2. `gender` - Gender (1=Male, 0=Female)
3. `total_bilirubin` - Total bilirubin (mg/dl)
4. `direct_bilirubin` - Direct bilirubin (mg/dl)
5. `alkaline_phosphotase` - Alkaline phosphatase (IU/L)
6. `sgpt` - SGPT/ALT (IU/L)
7. `sgot` - SGOT/AST (IU/L)
8. `total_proteins` - Total proteins (g/dl)
9. `albumin` - Albumin (g/dl)
10. `ag_ratio` - Albumin/Globulin ratio

## Performance Metrics (Test Set)
| Metric | Value |
|--------|-------|
| ROC-AUC | 0.50 |
| Accuracy | 0.71 |
| F1 Score | 0.00 |

## Preprocessing
- Missing values: SimpleImputer (median strategy)
- Scaling: StandardScaler

## Limitations
1. **SYNTHETIC DATA ONLY** - No clinical validity
2. **AUC ≈ 0.5** - No discriminative ability
3. **F1 = 0.0** - Complete failure on positive class
4. **No real patient data** - Generated from log-normal distributions
5. **Missing key features**: Viral hepatitis markers, alcohol history, imaging, biopsy
6. **Single ethnicity bias** - Based on Indian population structure only

## Intended Use
- **DEMO/EDUCATIONAL ONLY** - Not for any clinical use
- **API integration testing** only
- **Explicitly NOT for clinical decision making**

## Known Issues
- Model has no discriminative power (AUC=0.50)
- F1=0.0 indicates complete failure to identify liver disease cases
- Synthetic data relationships don't match real clinical patterns
- No external validation possible

## Ethical Considerations
- **MUST NOT BE USED CLINICALLY**
- Clearly labeled as synthetic demo
- Could cause harm if used for real patients

---
*This model card follows the Google Model Card Toolkit format. Last updated: 2025.*