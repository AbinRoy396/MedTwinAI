# Chronic Kidney Disease Risk Model Card

> **Historical record.** This card describes a superseded experiment. Claims and metrics below do not apply to the academic release. See the [active index](README.md).

## Model Overview
- **Model Name**: CKD Risk Predictor
- **Version**: 1.0
- **Model Type**: HistGradientBoostingClassifier (scikit-learn)
- **Task**: Binary classification (CKD presence/absence)
- **Target Population**: Adults at risk for chronic kidney disease

## Training Data

### Data Source
- **UCI Chronic Kidney Disease Dataset** (structure reference)
- **Training Data**: **SYNTHETIC / REALISTIC-SYNTHETIC** - Generated to match UCI CKD dataset statistical distributions

### Data Characteristics
- **Sample Size**: 400 synthetic records
- **Features**: 24 clinical variables (age, BP, specific gravity, albumin, sugar, RBC, pus cells, pus cell clumps, bacteria, BGR, BUN, serum creatinine, sodium, potassium, hemoglobin, PCV, WBC, RBC count, hypertension, diabetes, CAD, appetite, pedal edema, anemia)
- **Target**: Binary (0 = no CKD, 1 = CKD)
- **Class Balance**: ~37.5% positive, 62.5% negative
- **Generation Method**: Features sampled from distributions matching published UCI CKD dataset statistics; target generated via clinically-informed logistic model

### Data Type
- **Primary**: **SYNTHETIC / REALISTIC-SYNTHETIC** (not real patient data)
- **Based on**: Statistical properties of UCI CKD dataset
- **Real patient data**: None used in training

## Model Performance
- **AUC-ROC**: 0.4108
- **Accuracy**: 0.7375
- **F1-Score**: 0.8489
- **Test Set**: 20% stratified holdout

## Intended Use
- **DEMONSTRATION / PROTOTYPE ONLY**
- Educational purposes to show model structure
- **NOT FOR CLINICAL USE** - synthetic training data
- Requires retraining on real clinical data before any clinical consideration

## Limitations
- **Poor discriminative ability** (AUC ~0.41) - performs worse than chance
- **Synthetic training data only** - no real patient records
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