# Liver Disease Risk Model Card

> **Historical record.** This card describes a superseded experiment. Claims and metrics below do not apply to the academic release. See the [active index](README.md).

## Model Overview
- **Model Name**: Liver Disease Risk Predictor
- **Version**: 1.0
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Task**: Binary classification (liver disease presence/absence)
- **Target Population**: Adults at risk for liver disease

## Training Data

### Data Source
- **Indian Liver Patient Dataset** (UCI Repository) - structure reference
- **Training Data**: **SYNTHETIC / REALISTIC-SYNTHETIC** - Generated to match Indian Liver Patient dataset statistical distributions

### Data Characteristics
- **Sample Size**: 583 synthetic records (matching original dataset size)
- **Features**: 10 clinical variables (age, gender, total bilirubin, direct bilirubin, alkaline phosphatase, SGPT, SGOT, total proteins, albumin, A/G ratio)
- **Target**: Binary (0 = no liver disease, 1 = liver disease)
- **Class Balance**: ~29% positive, 71% negative
- **Generation Method**: Features sampled from log-normal/normal distributions matching published dataset statistics; target generated via clinically-informed logistic model

### Data Type
- **Primary**: **SYNTHETIC / REALISTIC-SYNTHETIC** (not real patient data)
- **Based on**: Statistical properties of Indian Liver Patient dataset
- **Real patient data**: None used in training

## Model Performance
- **AUC-ROC**: 0.5035
- **Accuracy**: 0.7094
- **F1-Score**: 0.0000
- **Test Set**: 20% stratified holdout

## Intended Use
- **DEMONSTRATION / PROTOTYPE ONLY**
- Educational purposes to show model structure
- **NOT FOR CLINICAL USE** - synthetic training data
- Requires retraining on real clinical data before any clinical consideration

## Limitations
- **Near-chance discriminative ability** (AUC ~0.50)
- **Synthetic training data only** - no real patient records
- Zero F1-score indicates failure to identify positive class
- Generated target may not reflect true clinical decision boundaries
- No external validation
- Feature distributions approximated from literature, not empirical

## Ethical Considerations
- **Explicitly labeled as synthetic/demo model**
- Must not be used for clinical decision-making
- Requires complete retraining on validated clinical datasets
- Clear "prototype only" disclaimer required in all interfaces

## Version History
- v1.0: Initial synthetic demo release trained with scikit-learn 1.7.2