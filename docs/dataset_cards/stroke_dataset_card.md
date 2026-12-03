# Stroke Risk (Synthetic) Dataset Card

> **Historical record.** This card describes a superseded experiment. Claims and metrics below do not apply to the academic release. See the [active index](README.md).

## Dataset Overview
- **Name**: Synthetic Stroke Risk Training Dataset
- **Source**: Programmatically generated (no real patient data)
- **Reference**: CHADS2-VASc, Framingham Stroke Risk Profile, epidemiological literature
- **Version**: v1.0 (generated for MedTwinAI demo)

## Generation Method
- **Type**: **FULLY SYNTHETIC / REALISTIC-SYNTHETIC**
- **Method**: Features sampled from population epidemiology distributions; target via CHADS2-VASc/Framingham inspired logistic model
- **Sample Size**: 500 records
- **Seed**: np.random.seed(42) for reproducibility

## Variables (10 Features)
| Feature | Type | Description | Generation Distribution |
|---------|------|-------------|------------------------|
| age | Continuous | Age (years) | Normal(60, 15), clipped [18, 100] |
| bmi | Continuous | BMI (kg/m²) | Normal(28, 6), clipped [15, 50] |
| systolic_bp | Continuous | Systolic BP (mmHg) | Normal(135, 20), clipped [90, 220] |
| smoking | Binary | Current smoker | Choice: 1 (0.25), 0 (0.75) |
| diabetes | Binary | Diabetes mellitus | Choice: 1 (0.15), 0 (0.85) |
| heart_disease | Binary | Heart disease | Choice: 1 (0.2), 0 (0.8) |
| exercise | Binary | Regular exercise | Choice: 1 (0.6), 0 (0.4) |
| family_history | Binary | Stroke family history | Choice: 1 (0.3), 0 (0.7) |
| atrial_fib | Binary | Atrial fibrillation | Choice: 1 (0.1), 0 (0.9) |
| cholesterol | Continuous | Total cholesterol (mg/dl) | Normal(200, 40), clipped [100, 400] |

## Target Variable
- **Name**: target
- **Type**: Binary
- **Generation**: Logistic model inspired by CHADS2-VASc/Framingham:
  - logit = -6 + 0.06*age + 0.03*BMI + 0.015*SBP + 0.8*smoking + 0.9*diabetes + 1.2*heart_disease - 0.5*exercise + 0.6*family_hx + 2.5*AF + 0.005*chol
- **Class Balance**: ~19% positive (95/500), enforced then shuffled

## Data Quality
- **Missing Values**: None (synthetic)
- **Outliers**: Clipped at population bounds

## Ethical/Legal
- **Real Patient Data**: **NONE**
- **Privacy Risk**: None
- **License**: Generated for MedTwinAI demo/research

## Limitations
- **NOT REAL DATA**: No actual patient records
- **No Temporal/Longitudinal Data**: Stroke prediction requires time-to-event; this is cross-sectional risk score approximation
- **Distribution Approximation**: Marginals only; correlations NOT modeled
- **Target Validity**: Risk score approximation, not actual stroke outcomes
- **No Imaging/ECG**: AF detection, carotid stenosis, silent infarcts not included
- **Population**: General population epidemiology approximated; no specific cohort

## Intended Use
- **DEMONSTRATION / PROTOTYPE ONLY**
- Model architecture testing
- Pipeline development

## Not Suitable For
- **ANY CLINICAL USE**
- Stroke risk assessment (use validated scores: CHADS2-VASc, Framingham)
- Performance benchmarking
- Clinical validation
- Regulatory submissions