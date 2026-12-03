# Pneumonia Model Card

**Active registry status:** Unvalidated public benchmark (`candidate_unvalidated`). Clinical uncertainty is unestimated.

**Active version 3.0.** This research model uses MedMNIST PneumoniaMNIST. See the [public benchmark setup](../../README.md#public-disease-benchmarks), [current evaluation report](../evaluation_reports/pneumonia.md), and [metrics](../../ai/models/public_disease_metrics.json). The sections below describe the historical synthetic version.


## Model Overview
- **Model Name**: Pneumonia Risk Classifier
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Date Trained**: 2025
- **Data Source**: SYNTHETIC (Clinical feature structure, synthetic demo data)

## Dataset
- **Source**: Clinical pneumonia features - SYNTHETIC DATA
- **Samples**: 500 (synthetic)
- **Features**: 10 clinical features
- **Target**: Binary (0=no pneumonia, 1=pneumonia)
- **Class Distribution**: ~36% pneumonia
- **License**: Synthetic demo - no clinical validity

## Features (in model order)
1. `age` - Age in years
2. `fever` - Fever present (0=no, 1=yes)
3. `cough` - Cough present (0=no, 1=yes)
4. `shortness_of_breath` - Shortness of breath (0=no, 1=yes)
5. `oxygen_saturation` - Oxygen saturation (%)
6. `chest_pain` - Chest pain (0=no, 1=yes)
7. `smoking` - Smoking history (0=no, 1=yes)
8. `immunocompromised` - Immunocompromised (0=no, 1=yes)
9. `wbc` - White blood cell count
10. `crp` - C-reactive protein

## Performance Metrics (Test Set)
| Metric | Value |
|--------|-------|
| ROC-AUC | 0.54 |
| Accuracy | 0.62 |
| F1 Score | 0.00 |

## Preprocessing
- Missing values: SimpleImputer (median strategy)
- Scaling: StandardScaler

## Limitations
1. **SYNTHETIC DATA ONLY** - No clinical validity
2. **AUC = 0.54** - Barely better than random
3. **F1 = 0.0** - Complete failure on positive class
4. **No imaging data** - No chest X-ray features
5. **Missing key features**: Vital signs, sputum culture, procalcitonin, CURB-65 components
6. **No pathogen identification** - Bacterial vs viral not distinguished

## Intended Use
- **DEMO/EDUCATIONAL ONLY** - Not for any clinical use
- **API integration testing** only
- **Explicitly NOT for clinical decision making**

## Known Issues
- Model has minimal discriminative power (AUC=0.54)
- F1=0.0 indicates complete failure to identify pneumonia cases
- Synthetic clinical relationships don't match real patterns
- No validation on real pneumonia cohorts

## Ethical Considerations
- **MUST NOT BE USED CLINICALLY**
- Clearly labeled as synthetic demo
- Could delay appropriate antibiotic treatment if misused

---
*This model card follows the Google Model Card Toolkit format. Last updated: 2025.*