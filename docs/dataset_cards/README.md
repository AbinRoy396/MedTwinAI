# MedTwinAI Dataset Cards

## Overview
This directory contains dataset cards for all training datasets used by the 7 disease prediction models in MedTwinAI. Each dataset card documents the data source, generation method (for synthetic data), variables, target definition, quality issues, limitations, and intended use.

## Dataset Cards Summary

| Disease | Data Type | Source | Records | Status |
|---------|-----------|--------|---------|--------|
| [Heart Disease](heart_disease_dataset_card.md) | **REAL CLINICAL** | Cleveland + UCI (multi-center) | ~920 | Real data |
| [Diabetes](diabetes_dataset_card.md) | **REAL CLINICAL** | Pima Indians (NIDDK) | 768 | Real data (population-specific) |
| [CKD](ckd_dataset_card.md) | **SYNTHETIC** | Generated from UCI stats | 400 | Demo only |
| [Liver Disease](liver_disease_dataset_card.md) | **SYNTHETIC** | Generated from Indian Liver stats | 583 | Demo only |
| [Pneumonia](pneumonia_dataset_card.md) | **SYNTHETIC** | Generated from clinical literature | 500 | Demo only |
| [Stroke Risk](stroke_dataset_card.md) | **SYNTHETIC** | Generated from CHADS2-VASc/Framingham | 500 | Demo only |
| [Sepsis](sepsis_dataset_card.md) | **SYNTHETIC** | Generated from Sepsis-3/qSOFA lit | 500 | Demo only |

## Data Type Classification

### REAL CLINICAL DATA (2/7 datasets)
- Derived from actual patient records collected in clinical/epidemiological studies
- Includes: Heart Disease (Cleveland Clinic + multi-center UCI), Diabetes (Pima Indians cohort)
- **Limitations**: Era effects (1980s-1990s), selection bias, population specificity, no temporal validation

### SYNTHETIC / REALISTIC-SYNTHETIC (5/7 datasets)
- **No real patient records used**
- Generated programmatically to match published statistical distributions
- Target variables generated via clinically-informed logistic models
- **Explicitly labeled as prototype/demo only**
- **Not suitable for ANY clinical use**

## Important Disclaimers

1. **5 of 7 datasets are fully synthetic** - Generated for demonstration only
2. **Real datasets have significant limitations** - Era bias, population specificity, selection bias
3. **No external validation** - All models validated only on internal holdout sets
4. **No temporal/longitudinal data** - All datasets are cross-sectional
5. **Missing real-world complexity** - No measurement error, missingness patterns, comorbidities complexity

## Regulatory Status
- **Not suitable for clinical decision-making**
- **Not FDA-cleared/approved**
- **Not CE-marked**
- **Research/prototype use only**

## Generation Scripts
- Training script: `ai/train_all_diseases.py`
- Models saved to: `ai/models/*.joblib`
- Metrics saved to: `ai/models/all_metrics.json`

## Contact
For questions about dataset provenance or clinical validation requirements, contact the MedTwinAI team.