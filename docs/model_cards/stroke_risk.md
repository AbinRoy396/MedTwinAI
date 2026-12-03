# Stroke Risk Model Card

**Active registry status:** Synthetic demonstration (`synthetic_demo`). Clinical uncertainty is unestimated.

## Model Overview
- **Model Name**: Stroke Risk Classifier
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Date Trained**: 2025
- **Data Source**: SYNTHETIC (Clinical risk factors - CHADS₂-VASc inspired, synthetic demo data)

## Dataset
- **Source**: Clinical stroke risk factors - SYNTHETIC DATA
- **Samples**: 500 (synthetic)
- **Features**: 10 clinical features
- **Target**: Binary (0=no stroke, 1=stroke)
- **Class Distribution**: ~19% stroke risk
- **License**: Synthetic demo - no clinical validity

## Features (in model order)
1. `age` - Age in years
2. `bmi` - Body mass index
3. `systolic_bp` - Systolic blood pressure (mmHg)
4. `smoking` - Smoking (0=no, 1=yes)
5. `diabetes` - Diabetes (0=no, 1=yes)
6. `heart_disease` - Heart disease (0=no, 1=yes)
7. `exercise` - Regular exercise (0=no, 1=yes)
8. `family_history` - Family history of stroke (0=no, 1=yes)
9. `atrial_fib` - Atrial fibrillation (0=no, 1=yes)
10. `cholesterol` - Total cholesterol (mg/dl)

## Performance Metrics (Test Set)
| Metric | Value |
|--------|-------|
| ROC-AUC | 0.52 |
| Accuracy | 0.88 |
| F1 Score | 0.94 |

## Preprocessing
- Missing values: SimpleImputer (median strategy)
- Scaling: StandardScaler

## Limitations
1. **SYNTHETIC DATA ONLY** - No clinical validity
2. **AUC = 0.52** - Barely better than random
3. **High accuracy/F1 but low AUC** - Threshold-dependent metrics misleading
4. **CHADS₂-VASc inspired but synthetic** - Not trained on real stroke outcomes
5. **Missing key features**: Prior TIA/stroke, vascular disease, anticoagulation status, MRI findings
6. **No time-to-event** - Binary outcome ignores timing

## Intended Use
- **DEMO/EDUCATIONAL ONLY** - Not for any clinical use
- **API integration testing** only
- **Explicitly NOT for clinical decision making**

## Known Issues
- AUC=0.52 indicates no meaningful discrimination despite high accuracy/F1
- Synthetic data doesn't capture real stroke risk complexity
- No external validation on stroke cohorts
- Atrial fibrillation weight may be unrealistic

## Ethical Considerations
- **MUST NOT BE USED CLINICALLY**
- Clearly labeled as synthetic demo
- Could miss high-risk patients or cause unnecessary anxiety

---
*This model card follows the Google Model Card Toolkit format. Last updated: 2025.*