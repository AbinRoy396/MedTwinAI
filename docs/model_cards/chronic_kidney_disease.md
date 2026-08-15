# Chronic Kidney Disease (CKD) Model Card

## Model Overview
- **Model Name**: CKD Risk Classifier
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Date Trained**: 2025
- **Data Source**: SYNTHETIC (UCI CKD dataset structure, synthetic demo data)

## Dataset
- **Source**: UCI Chronic Kidney Disease dataset structure - SYNTHETIC DATA
- **Samples**: 400 (synthetic)
- **Features**: 24 clinical/lab features
- **Target**: Binary (ckd / notckd)
- **Class Distribution**: ~37.5% CKD, ~62.5% not CKD
- **License**: Synthetic demo - no clinical validity

## Features (in model order)
1. `age` - Age in years
2. `bp` - Blood pressure (mmHg)
3. `sg` - Specific gravity
4. `al` - Albumin (0-5)
5. `su` - Sugar (0-5)
6. `rbc` - Red blood cells (0=normal, 1=abnormal)
7. `pc` - Pus cells (0=normal, 1=abnormal)
8. `pcc` - Pus cell clumps (0=notpresent, 1=present)
9. `ba` - Bacteria (0=notpresent, 1=present)
10. `bgr` - Blood glucose random (mg/dl)
11. `bu` - Blood urea (mg/dl)
12. `sc` - Serum creatinine (mg/dl)
13. `sod` - Sodium (mEq/L)
14. `pot` - Potassium (mEq/L)
15. `hemo` - Hemoglobin (gms)
16. `pcv` - Packed cell volume
17. `wc` - White blood cell count
18. `rc` - Red blood cell count
19. `htn` - Hypertension (0=no, 1=yes)
20. `dm` - Diabetes mellitus (0=no, 1=yes)
21. `cad` - Coronary artery disease (0=no, 1=yes)
22. `appet` - Appetite (0=good, 1=poor)
23. `pe` - Pedal edema (0=no, 1=yes)
24. `ane` - Anemia (0=no, 1=yes)

## Performance Metrics (Test Set)
| Metric | Value |
|--------|-------|
| ROC-AUC | 0.41 |
| Accuracy | 0.74 |
| F1 Score | 0.85 |

## Preprocessing
- Missing values: SimpleImputer (median strategy)
- Scaling: StandardScaler
- Categorical encoding: Binary (0/1)

## Limitations
1. **SYNTHETIC DATA ONLY** - No clinical validity whatsoever
2. **AUC < 0.5** - Model performs worse than random
3. **No real patient data** - Generated from statistical distributions
4. **Simplified relationships** - Logistic probability model, not real clinical data
5. **Missing key features**: eGFR, albuminuria (UACR), imaging, biopsy
6. **No temporal data** - Single timepoint only

## Intended Use
- **DEMO/EDUCATIONAL ONLY** - Not for any clinical use
- **API integration testing** only
- **Explicitly NOT for clinical decision making**

## Known Issues
- Model performs worse than random guessing (AUC=0.41)
- F1 score artificially high due to class imbalance handling
- Feature importance meaningless on synthetic data
- No calibration possible

## Ethical Considerations
- **MUST NOT BE USED CLINICALLY**
- Clearly labeled as synthetic demo
- Could cause harm if used for real patients

---
*This model card follows the Google Model Card Toolkit format. Last updated: 2025.*