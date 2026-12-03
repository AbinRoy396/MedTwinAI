# CKD Model Card

**Active registry status:** Unvalidated public benchmark (`candidate_unvalidated`). Clinical uncertainty is unestimated.

**Active version 3.0.** This research model uses UCI Chronic Kidney Disease. See the [public benchmark setup](../../README.md#public-disease-benchmarks), [current evaluation report](../evaluation_reports/ckd.md), and [metrics](../../ai/models/public_disease_metrics.json). The sections below describe the historical synthetic version.


## Model Overview
- **Model Name**: CKD Risk Classifier
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Date Trained**: 2025
- **Data Source**: SYNTHETIC (Clinical CKD risk factors - CKD-EPI/KDIGO inspired, synthetic demo data)

## Dataset
- **Source**: Clinical CKD risk factors - SYNTHETIC DATA
- **Samples**: 500 (synthetic)
- **Features**: 10 clinical/lab features
- **Target**: Binary (0=no CKD, 1=CKD eGFR <60)
- **Class Distribution**: ~22% CKD
- **License**: Synthetic demo - no clinical validity

## Features (in model order)
1. `age` - Age in years
2. `gender` - Gender (1=Male, 0=Female)
3. `systolic_bp` - Systolic blood pressure (mmHg)
4. `diastolic_bp` - Diastolic blood pressure (mmHg)
5. `diabetes` - Diabetes mellitus (0=no, 1=yes)
6. `cardiovascular_disease` - CVD history (0=no, 1=yes)
7. `hemoglobin` - Hemoglobin (g/dL)
8. `albumin` - Serum albumin (g/dL)
9. `bun` - Blood urea nitrogen (mg/dL)
10. `serum_creatinine` - Serum creatinine (mg/dL)

## Performance Metrics (Test Set)
| Metric | Value |
|--------|-------|
| ROC-AUC | 0.51 |
| Accuracy | 0.78 |
| F1 Score | 0.00 |

## Preprocessing
- Missing values: SimpleImputer (median strategy)
- Scaling: StandardScaler

## Limitations
1. **SYNTHETIC DATA ONLY** - No clinical validity
2. **AUC = 0.51** - Barely better than random
3. **F1 = 0.0** - Complete failure on positive class
4. **CKD-EPI inspired but synthetic** - Not trained on real CKD outcomes
5. **Missing key features**: Albuminuria (UACR/ACR), eGFR trajectory, etiology, medications, anemia markers, bone-mineral parameters
6. **No KDIGO staging** - Binary only, no G1-G5 / A1-A3 staging

## Intended Use
- **DEMO/EDUCATIONAL ONLY** - Not for any clinical use
- **API integration testing** only
- **Explicitly NOT for clinical decision making**

## Known Issues
- AUC=0.51 indicates no meaningful discrimination despite moderate accuracy
- F1=0.0 complete failure to identify CKD cases
- Synthetic data doesn't capture real CKD complexity
- No albuminuria = cannot apply KDIGO staging
- Single eGFR snapshot insufficient for CKD diagnosis (requires 3 months)

## Ethical Considerations
- **MUST NOT BE USED CLINICALLY**
- Clearly labeled as synthetic demo
- Could miss CKD patients needing nephroprotective therapy
- Could delay dialysis planning and transplant referral

---
*This model card follows the Google Model Card Toolkit format. Last updated: 2025.*