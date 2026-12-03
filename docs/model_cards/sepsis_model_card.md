# Sepsis Risk Model Card

> **Historical record.** This card describes a superseded experiment. Claims and metrics below do not apply to the academic release. See the [active index](README.md).

## Model Overview
- **Model Name**: Sepsis Risk Predictor
- **Version**: 1.0
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Task**: Binary classification (sepsis presence/imminent risk)
- **Target Population**: Hospitalized adults / ED patients with suspected infection

## Training Data

### Data Source
- **Training Data**: **SYNTHETIC / REALISTIC-SYNTHETIC** - Generated based on qSOFA, SOFA, and Sepsis-3 criteria literature

### Data Characteristics
- **Sample Size**: 500 synthetic records
- **Features**: 10 clinical variables (age, temperature, heart rate, respiratory rate, WBC count, oxygen saturation, MAP, lactate, sepsis history, immunocompromised status)
- **Target**: Binary (0 = no sepsis, 1 = sepsis)
- **Class Balance**: ~24% positive, 76% negative
- **Generation Method**: Features sampled from distributions reflecting ICU/ED populations; target generated via logistic model incorporating qSOFA components (RR>22, MAP<65, GCS<15), SIRS criteria, and lactate

### Data Type
- **Primary**: **SYNTHETIC / REALISTIC-SYNTHETIC** (not real patient data)
- **Based on**: Sepsis-3 definitions, qSOFA, SOFA scores, clinical literature
- **Real patient data**: None used in training

## Model Performance
- **AUC-ROC**: 0.4624
- **Accuracy**: 0.6500
- **F1-Score**: 0.0000
- **Test Set**: 20% stratified holdout

## Intended Use
- **DEMONSTRATION / PROTOTYPE ONLY**
- Educational purposes to show model structure
- **NOT FOR CLINICAL USE** - synthetic training data
- Requires retraining on real clinical data before any clinical consideration

## Limitations
- **Below-chance discriminative ability** (AUC ~0.46)
- **Synthetic training data only** - no real patient records
- Zero F1-score indicates failure to identify positive class
- Generated target based on clinical criteria, not confirmed sepsis outcomes
- No temporal dynamics (sepsis evolves over time)
- No external validation
- Missing key features (blood cultures, source control, antibiotics timing)

## Ethical Considerations
- **Explicitly labeled as synthetic/demo model**
- Must not be used for clinical decision-making
- Sepsis is time-critical; false negatives have severe consequences
- Requires complete retraining on validated clinical datasets with confirmed sepsis outcomes
- Clear "prototype only" disclaimer required in all interfaces

## Version History
- v1.0: Initial synthetic demo release trained with scikit-learn 1.7.2