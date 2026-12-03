# Heart Disease Model Card

**Active registry status:** Unvalidated public benchmark (`candidate_unvalidated`). Clinical uncertainty is unestimated.

The active candidate is version 3.0, a seven-input logistic regression benchmark for the historical angiographic label. It uses a named preprocessing pipeline, a versioned decision threshold chosen from Cleveland training-only out-of-fold predictions, and per-prediction contributors are signed log-odds differences relative to Cleveland reference values. See the [current evaluation report](../evaluation_reports/heart_disease.md). The historical version 1 card follows.

## Model Overview
- **Model Name**: Heart Disease Risk Classifier
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Date Trained**: 2025
- **Data Source**: REAL (UCI Cleveland Heart Disease Dataset)
- **Status**: **UNVALIDATED - Audit Required**

## Dataset
- **Source**: UCI Machine Learning Repository - Cleveland Heart Disease Dataset
- **Samples**: 303 (after cleaning)
- **Features**: 13 clinical features
- **Target**: Binary (0 = no disease, 1 = disease present)
- **Class Distribution**: ~55% no disease, ~45% disease
- **License**: UCI (CC BY 4.0)

## Features (in model order)
1. `age` - Age in years
2. `cp` - Chest pain type (0=typical angina, 1=atypical angina, 2=non-anginal pain, 3=asymptomatic)
3. `thal` - Thalassemia (0=normal, 1=fixed defect, 2=reversible defect, 3=unknown)
4. `restecg` - Resting ECG (0=normal, 1=ST-T abnormality, 2=LVH)
5. `trestbps` - Resting blood pressure (mmHg)
6. `oldpeak` - ST depression induced by exercise
7. `chol` - Serum cholesterol (mg/dl)
8. `thalach` - Maximum heart rate achieved
9. `fbs` - Fasting blood sugar > 120 mg/dl (1=true, 0=false)
10. `slope` - Slope of peak exercise ST segment (0=upsloping, 1=flat, 2=downsloping)
11. `sex` - Sex (1=male, 0=female)
12. `ca` - Number of major vessels (0-3)
13. `exang` - Exercise induced angina (1=yes, 0=no)

## Performance Metrics

The [2026 audit reproduction](../evaluation_reports/heart_disease.md#version-1-audit-reproduction-on-27-november-2026) documents the corrected preprocessing comparison and the fixed-pipeline internal benchmark.
| Metric | Value | Source |
|--------|-------|--------|
| ROC-AUC | **0.88 ± 0.02** | Internal stratified five-fold cross-validation |
| ROC-AUC | 0.74 | Saved artifact on full dataset |
| ROC-AUC | 0.99 | **SUSPECT** - Original test-set claim (not reproducible) |
| Accuracy | 0.81 ± 0.02 | Internal five-fold cross-validation |
| F1 Score | 0.79 ± 0.03 | Internal five-fold cross-validation |

**The 0.99 AUC claim is not reproducible and must not be cited.**

## Preprocessing
- Missing values: SimpleImputer (median strategy)
- Scaling: StandardScaler
- Categorical: Already encoded as integers
- **Audit**: The saved preprocessing statistics match the full Cleveland benchmark after aligning the input columns.

## Limitations
1. **AUC discrepancy**: Reported 0.99, fixed-pipeline internal CV 0.88, and saved artifact 0.74
2. **Saved artifact broken**: Predicts only positive class (requires retraining)
3. **Dataset age**: Cleveland dataset from 1988 - may not reflect current populations
4. **Population bias**: Primarily Caucasian male patients from single center
5. **Target definition**: Original dataset has 5-class severity; binarized to presence/absence
6. **No external validation**: Not validated on independent cohorts
7. **Missing features**: No troponin, echocardiography, or coronary angiography data
8. **Small sample size**: 303 samples limits generalizability

## Intended Use
- **Research/prototype only** - Not clinically validated
- **Educational** - Demonstrate API integration and audit process
- **Explicitly NOT for clinical decision making**

## Known Issues
- Saved model artifact is broken (predicts all class 1)
- Original 0.99 AUC suggests potential data leakage in original evaluation
- High accuracy may not generalize to diverse populations
- F1=0 reported for some classes in multi-class original formulation

## Ethical Considerations
- Do not use as sole basis for clinical decisions
- May exhibit bias against underrepresented populations
- Transparency: Model predictions include feature contributions
- **Audit trail**: The evaluation report documents the internal cross-validation and the artifact checks.

---
*This model card follows the Google Model Card Toolkit format. Last updated: 2025 (audited 2025-08-15).*
