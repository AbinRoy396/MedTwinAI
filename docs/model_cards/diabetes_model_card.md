# Type 2 Diabetes Risk Model Card

> **Historical record.** This card describes a superseded experiment. Claims and metrics below do not apply to the academic release. See the [active index](README.md).

## Model Overview
- **Model Name**: Diabetes Risk Predictor
- **Version**: 1.0
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Task**: Binary classification (diabetes diagnosis)
- **Target Population**: Adults at risk for type 2 diabetes

## Training Data

### Data Source
- **Pima Indians Diabetes Dataset** (UCI Repository / National Institute of Diabetes and Digestive and Kidney Diseases)
- 768 female patients of Pima Indian heritage, aged 21+, living near Phoenix, Arizona

### Data Characteristics
- **Sample Size**: 768 records
- **Features**: 8 clinical variables (pregnancies, glucose, blood pressure, skin thickness, insulin, BMI, diabetes pedigree function, age)
- **Target**: Binary (0 = non-diabetic, 1 = diabetic per WHO criteria)
- **Class Balance**: ~35% positive, 65% negative
- **Missing Values**: Several features have physiologically implausible zeros (glucose, BP, skin thickness, insulin, BMI) - handled via median imputation

### Data Type
- **Primary**: **REAL CLINICAL DATA** (Pima Indians cohort)
- **Note**: Population-specific cohort (Pima Indian women only)
- **Synthetic**: None

## Model Performance
- **AUC-ROC**: 0.5502
- **Accuracy**: 0.9221
- **F1-Score**: 0.9595
- **Test Set**: 20% stratified holdout

## Intended Use
- Risk screening for type 2 diabetes in similar populations
- **NOT for standalone diagnosis** - requires clinical confirmation (HbA1c, OGTT)
- Population-specific: primarily validated in Pima Indian women

## Limitations
- **Low discriminative ability** (AUC ~0.55) - model performs near chance
- Population-specific: Pima Indian women only; limited generalizability
- Original dataset from 1980s-1990s
- No external validation on diverse populations
- High class imbalance challenges model learning

## Ethical Considerations
- Requires clinician oversight
- **Not validated for men, non-Pima populations, or pediatric use**
- Risk of false reassurance due to low AUC
- Population-specific bias must be communicated

## Version History
- v1.0: Initial release trained with scikit-learn 1.7.2