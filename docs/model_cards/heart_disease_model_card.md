# Heart Disease Risk Model Card

> **Historical record.** This card describes a superseded experiment. Claims and metrics below do not apply to the academic release. See the [active index](README.md).

## Model Overview
- **Model Name**: Heart Disease Risk Predictor
- **Version**: 1.0
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Task**: Binary classification (presence/absence of heart disease)
- **Target Population**: Adults with suspected coronary artery disease

## Training Data

### Data Sources
1. **Cleveland Heart Disease Dataset** (UCI Repository)
   - 303 patients from Cleveland Clinic Foundation
   - 13 clinical features + target
   - Real clinical data collected 1988-1990
   
2. **Supplementary UCI Heart Disease Data**
   - Additional records from Hungarian, Swiss, and VA Long Beach datasets
   - Combined with Cleveland data for training

### Data Characteristics
- **Sample Size**: ~600 records (combined)
- **Features**: 13 clinical variables (age, sex, chest pain type, resting BP, cholesterol, fasting BS, resting ECG, max HR, exercise angina, ST depression, ST slope, major vessels, thalassemia)
- **Target**: Binary (0 = no disease, 1 = disease - any stenosis >50%)
- **Class Balance**: ~54% positive, 46% negative
- **Missing Values**: Present in original (marked as '?'), handled via median imputation

### Data Type
- **Primary**: **REAL CLINICAL DATA** (Cleveland Clinic Foundation)
- **Supplementary**: Real clinical data from multiple international centers
- **Synthetic**: None

## Model Performance
- **AUC-ROC**: 0.9924
- **Accuracy**: 0.9344
- **F1-Score**: 0.9286
- **Test Set**: 20% stratified holdout

## Intended Use
- Clinical decision support for cardiology referral
- Risk stratification in primary care
- **NOT for standalone diagnosis** - requires clinician review

## Limitations
- Training data from 1980s-1990s; may not reflect current populations
- Limited demographic diversity in original cohorts
- Single-center bias (primarily Cleveland)
- No temporal validation

## Ethical Considerations
- Requires clinician oversight for all predictions
- Not validated for pediatric populations
- May have reduced performance in underrepresented groups

## Version History
- v1.0: Initial release trained with scikit-learn 1.7.2