# Diabetes Model Card

**Active registry status:** Unvalidated public benchmark (`candidate_unvalidated`). Clinical uncertainty is unestimated.

**Active version 3.0.** This research model uses OpenML Pima Indians Diabetes (dataset 37). See the [public benchmark setup](../../README.md#public-disease-benchmarks), [current evaluation report](../evaluation_reports/diabetes.md), and [metrics](../../ai/models/public_disease_metrics.json). The sections below describe the historical synthetic version.


## Model Overview
- **Model Name**: Diabetes Risk Classifier
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Version**: 1.0
- **Date Trained**: 2025
- **Data Source**: REAL (Pima Indians Diabetes Dataset - UCI)

## Dataset
- **Source**: UCI Machine Learning Repository - Pima Indians Diabetes
- **Samples**: 768
- **Features**: 8 clinical features
- **Target**: Binary (0 = no diabetes, 1 = diabetes)
- **Class Distribution**: ~65% no diabetes, ~35% diabetes
- **License**: UCI (CC BY 4.0)

## Features (in model order)
1. `pregnancies` - Number of pregnancies
2. `glucose` - Plasma glucose concentration (mg/dl) - 2hr OGTT
3. `blood_pressure` - Diastolic blood pressure (mmHg)
4. `skin_thickness` - Triceps skin fold thickness (mm)
5. `insulin` - 2-Hour serum insulin (mu U/ml)
6. `bmi` - Body mass index (kg/m²)
7. `diabetes_pedigree` - Diabetes pedigree function
8. `age` - Age in years

## Performance Metrics (Test Set)
| Metric | Value |
|--------|-------|
| ROC-AUC | 0.55 |
| Accuracy | 0.92 |
| F1 Score | 0.96 |
| Precision | - |
| Recall | - |

## Preprocessing
- Missing values: SimpleImputer (median strategy) - zeros in clinical fields treated as missing
- Scaling: StandardScaler

## Limitations
1. **Population specificity**: Pima Indian women only (ages 21+, Arizona)
2. **Synthetic training**: Current model trained on synthetic data mimicking Pima statistics, not actual dataset
3. **Class imbalance handling**: Artificially balanced during training
4. **Missing clinical variables**: No HbA1c, fasting glucose, family history, ethnicity
5. **AUC near 0.5**: Current synthetic training yields non-discriminative model
6. **Zero values**: Original dataset has physiologically impossible zeros (glucose=0, BP=0) requiring imputation

## Intended Use
- **Clinical decision support only** - not for diagnosis
- **Risk awareness** for high-risk populations
- **Requires clinician review** and confirmatory testing (HbA1c, fasting glucose)

## Known Issues
- Current model AUC=0.55 indicates poor discrimination
- F1=0.96 but AUC=0.55 suggests threshold-dependent metrics may be misleading
- Trained on synthetic data, not actual Pima dataset
- Not validated on diverse populations

## Ethical Considerations
- Pima Indian community concerns about genetic research
- Model trained on specific ethnic group - not generalizable
- Do not use for screening without confirmatory testing

---
*This model card follows the Google Model Card Toolkit format. Last updated: 2025.*