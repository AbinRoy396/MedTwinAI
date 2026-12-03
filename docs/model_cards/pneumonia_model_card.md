# Pneumonia Risk Model Card

> **Historical record.** This card describes a superseded experiment. Claims and metrics below do not apply to the academic release. See the [active index](README.md).

## Model Overview
- **Model Name**: Pneumonia Risk Predictor
- **Version**: 1.0
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Task**: Binary classification (pneumonia presence/absence)
- **Target Population**: Adults presenting with respiratory symptoms

## Training Data

### Data Source
- **Training Data**: **SYNTHETIC / REALISTIC-SYNTHETIC** - Generated from clinical literature on pneumonia risk factors

### Data Characteristics
- **Sample Size**: 500 synthetic records
- **Features**: 10 clinical variables (age, fever, cough, shortness of breath, oxygen saturation, chest pain, smoking history, immunocompromised status, WBC count, CRP)
- **Target**: Binary (0 = no pneumonia, 1 = pneumonia)
- **Class Balance**: ~36% positive, 64% negative
- **Generation Method**: Features sampled from distributions reflecting clinical literature; target generated via clinically-informed logistic model incorporating CURB-65 and clinical gestalt factors

### Data Type
- **Primary**: **SYNTHETIC / REALISTIC-SYNTHETIC** (not real patient data)
- **Based on**: Clinical literature on pneumonia presentation and risk factors
- **Real patient data**: None used in training

## Model Performance
- **AUC-ROC**: 0.5437
- **Accuracy**: 0.6200
- **F1-Score**: 0.0000
- **Test Set**: 20% stratified holdout

## Intended Use
- **DEMONSTRATION / PROTOTYPE ONLY**
- Educational purposes to show model structure
- **NOT FOR CLINICAL USE** - synthetic training data
- Requires retraining on real clinical data before any clinical consideration

## Limitations
- **Poor discriminative ability** (AUC ~0.54)
- **Synthetic training data only** - no real patient records
- Zero F1-score indicates failure to identify positive class
- Generated target may not reflect true clinical decision boundaries
- No external validation
- Does not incorporate imaging (CXR) which is standard for pneumonia diagnosis

## Ethical Considerations
- **Explicitly labeled as synthetic/demo model**
- Must not be used for clinical decision-making
- Requires complete retraining on validated clinical datasets
- Clear "prototype only" disclaimer required in all interfaces

## Version History
- v1.0: Initial synthetic demo release trained with scikit-learn 1.7.2