# Stroke Risk Model Card

> **Historical record.** This card describes a superseded experiment. Claims and metrics below do not apply to the academic release. See the [active index](README.md).

## Model Overview
- **Model Name**: Stroke Risk Predictor
- **Version**: 1.0
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Task**: Binary classification (stroke risk - high vs low)
- **Target Population**: Adults for primary stroke prevention risk assessment

## Training Data

### Data Source
- **Training Data**: **SYNTHETIC / REALISTIC-SYNTHETIC** - Generated based on CHADS2-VASc and Framingham risk factor distributions

### Data Characteristics
- **Sample Size**: 500 synthetic records
- **Features**: 10 clinical variables (age, BMI, systolic BP, smoking, diabetes, heart disease, exercise, family history, atrial fibrillation, cholesterol)
- **Target**: Binary (0 = low stroke risk, 1 = high stroke risk)
- **Class Balance**: ~19% positive, 81% negative
- **Generation Method**: Features sampled from distributions reflecting population epidemiology; target generated via logistic model inspired by CHADS2-VASc and Framingham stroke risk scores

### Data Type
- **Primary**: **SYNTHETIC / REALISTIC-SYNTHETIC** (not real patient data)
- **Based on**: Clinical risk score frameworks (CHADS2-VASc, Framingham)
- **Real patient data**: None used in training

## Model Performance
- **AUC-ROC**: 0.5223
- **Accuracy**: 0.8800
- **F1-Score**: 0.9362
- **Test Set**: 20% stratified holdout

## Intended Use
- **DEMONSTRATION / PROTOTYPE ONLY**
- Educational purposes to show model structure
- **NOT FOR CLINICAL USE** - synthetic training data
- Requires retraining on real clinical data before any clinical consideration

## Limitations
- **Near-chance discriminative ability** (AUC ~0.52)
- **Synthetic training data only** - no real patient records
- High accuracy driven by class imbalance (81% negative class)
- Generated target based on risk scores, not actual stroke outcomes
- No temporal validation (stroke prediction requires longitudinal data)
- No external validation

## Ethical Considerations
- **Explicitly labeled as synthetic/demo model**
- Must not be used for clinical decision-making
- Requires complete retraining on validated clinical datasets with actual stroke outcomes
- Clear "prototype only" disclaimer required in all interfaces

## Version History
- v1.0: Initial synthetic demo release trained with scikit-learn 1.7.2