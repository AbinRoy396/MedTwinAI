# Sepsis Model Card

**Active registry status:** Synthetic demonstration (`synthetic_demo`). Clinical uncertainty is unestimated.

## Model Overview
- **Model Name**: Sepsis Risk Classifier
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Date Trained**: 2025
- **Data Source**: SYNTHETIC (qSOFA + clinical criteria inspired, synthetic demo data)

## Dataset
- **Source**: Clinical sepsis criteria - SYNTHETIC DATA
- **Samples**: 500 (synthetic)
- **Features**: 10 clinical features
- **Target**: Binary (0=no sepsis, 1=sepsis)
- **Class Distribution**: ~24% sepsis
- **License**: Synthetic demo - no clinical validity

## Features (in model order)
1. `age` - Age in years
2. `temperature` - Body temperature (Celsius)
3. `heart_rate` - Heart rate (bpm)
4. `respiratory_rate` - Respiratory rate (breaths/min)
5. `wbc_count` - White blood cell count
6. `oxygen_saturation` - Oxygen saturation (%)
7. `map` - Mean arterial pressure (mmHg)
8. `lactate` - Serum lactate (mmol/L)
9. `sepsis_history` - Prior sepsis (0=no, 1=yes)
10. `immunocompromised` - Immunocompromised (0=no, 1=yes)

## Performance Metrics (Test Set)
| Metric | Value |
|--------|-------|
| ROC-AUC | 0.46 |
| Accuracy | 0.65 |
| F1 Score | 0.00 |

## Preprocessing
- Missing values: SimpleImputer (median strategy)
- Scaling: StandardScaler

## Limitations
1. **SYNTHETIC DATA ONLY** - No clinical validity
2. **AUC = 0.46** - Worse than random guessing
3. **F1 = 0.0** - Complete failure on positive class
4. **qSOFA inspired but synthetic** - Not trained on real sepsis outcomes (Sepsis-3)
5. **Missing key features**: SOFA score components, blood cultures, procalcitonin, source of infection, organ dysfunction scores
6. **No time-series** - Sepsis is dynamic; single timepoint insufficient

## Intended Use
- **DEMO/EDUCATIONAL ONLY** - Not for any clinical use
- **API integration testing** only
- **Explicitly NOT for clinical decision making**

## Known Issues
- AUC < 0.5 indicates model performs worse than random
- F1=0.0 complete failure to identify sepsis cases
- Could dangerously miss septic patients if used clinically
- Lactate threshold not properly modeled

## Ethical Considerations
- **MUST NOT BE USED CLINICALLY - PATIENT SAFETY RISK**
- Sepsis requires immediate recognition; false negatives fatal
- Clearly labeled as synthetic demo
- Could delay life-saving treatment if misused

---
*This model card follows the Google Model Card Toolkit format. Last updated: 2025.*