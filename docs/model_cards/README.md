# MedTwinAI Model Cards

## Overview
This directory contains model cards for all 7 disease prediction models in MedTwinAI. Each model card documents the training data source, data type (real vs synthetic), performance metrics, intended use, limitations, and ethical considerations.

## Model Cards Summary

| Disease | Data Type | AUC-ROC | Status |
|---------|-----------|---------|--------|
| [Heart Disease](heart_disease_model_card.md) | **REAL CLINICAL DATA** (Cleveland + UCI) | 0.9924 | Production-ready* |
| [Diabetes](diabetes_model_card.md) | **REAL CLINICAL DATA** (Pima Indians) | 0.5502 | Limited generalizability |
| [CKD](ckd_model_card.md) | **SYNTHETIC / REALISTIC-SYNTHETIC** | 0.4108 | Demo only |
| [Liver Disease](liver_disease_model_card.md) | **SYNTHETIC / REALISTIC-SYNTHETIC** | 0.5035 | Demo only |
| [Pneumonia](pneumonia_model_card.md) | **SYNTHETIC / REALISTIC-SYNTHETIC** | 0.5437 | Demo only |
| [Stroke Risk](stroke_model_card.md) | **SYNTHETIC / REALISTIC-SYNTHETIC** | 0.5223 | Demo only |
| [Sepsis](sepsis_model_card.md) | **SYNTHETIC / REALISTIC-SYNTHETIC** | 0.4624 | Demo only |

*Heart disease model uses real clinical data but has limitations (1980s data, single-center bias). Requires clinician review.

## Data Type Classification

### REAL CLINICAL DATA
- Derived from actual patient records
- Collected in clinical settings
- Includes: Heart Disease (Cleveland), Diabetes (Pima Indians)

### SYNTHETIC / REALISTIC-SYNTHETIC
- Generated programmatically to match published statistical distributions
- No real patient records used
- Includes: CKD, Liver Disease, Pneumonia, Stroke Risk, Sepsis

## Important Disclaimers

1. **All models require clinician review** - No model output should be used as standalone clinical decision
2. **Synthetic models are prototypes only** - 5 of 7 models trained on synthetic data
3. **Population specificity** - Real-data models trained on specific cohorts (Cleveland, Pima Indians)
4. **Temporal limitations** - Real datasets from 1980s-1990s may not reflect current populations
5. **No external validation** - All models validated only on internal holdout sets

## Regulatory Status
- **Not FDA-cleared/approved**
- **Not CE-marked**
- **Research/prototype use only**
- Requires clinical validation before any clinical deployment

## Version Information
- All models trained with scikit-learn 1.7.2
- Model artifacts saved as joblib files in `ai/models/`
- Training script: `ai/train_all_diseases.py`

## Contact
For questions about model cards or clinical validation requirements, contact the MedTwinAI team.