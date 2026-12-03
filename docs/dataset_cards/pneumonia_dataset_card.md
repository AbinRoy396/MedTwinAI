# Pneumonia (Synthetic) Dataset Card

> **Historical record.** This card describes a superseded experiment. Claims and metrics below do not apply to the academic release. See the [active index](README.md).

## Dataset Overview
- **Name**: Synthetic Pneumonia Training Dataset
- **Source**: Programmatically generated (no real patient data)
- **Reference**: Clinical literature on pneumonia risk factors and presentation
- **Version**: v1.0 (generated for MedTwinAI demo)

## Generation Method
- **Type**: **FULLY SYNTHETIC / REALISTIC-SYNTHETIC**
- **Method**: Features sampled from distributions reflecting clinical literature; target via CURB-65/clinical gestalt informed logistic model
- **Sample Size**: 500 records
- **Seed**: np.random.seed(42) for reproducibility

## Variables (10 Features)
| Feature | Type | Description | Generation Distribution |
|---------|------|-------------|------------------------|
| age | Continuous | Age (years) | Normal(55, 20), clipped [0, 100] |
| fever | Binary | Fever >38°C | Choice: 1 (0.7), 0 (0.3) |
| cough | Binary | Cough present | Choice: 1 (0.8), 0 (0.2) |
| shortness_of_breath | Binary | Dyspnea | Choice: 1 (0.7), 0 (0.3) |
| oxygen_saturation | Continuous | SpO2 (%) | Normal(94, 4), clipped [70, 100] |
| chest_pain | Binary | Pleuritic chest pain | Choice: 1 (0.5), 0 (0.5) |
| smoking | Binary | Current/former smoker | Choice: 1 (0.3), 0 (0.7) |
| immunocompromised | Binary | Immunocompromised | Choice: 1 (0.1), 0 (0.9) |
| wbc | Continuous | WBC count (/μL) | LogNormal(2.2, 0.5)*1000, clipped [2000, 30000] |
| crp | Continuous | CRP (mg/L) | LogNormal(3, 1.5), clipped [1, 300] |

## Target Variable
- **Name**: target
- **Type**: Binary
- **Generation**: Logistic model incorporating CURB-65 components:
  - logit = -3 + 0.02*age + 1.5*fever + 1.2*cough + 1.3*sob - 0.1*SpO2 + 0.8*chest_pain + 0.6*smoking + 1.5*immunocompromised + 0.0002*WBC + 0.01*CRP
- **Class Balance**: ~36% positive (180/500), enforced then shuffled

## Data Quality
- **Missing Values**: None (synthetic)
- **Outliers**: Clipped at clinical bounds

## Ethical/Legal
- **Real Patient Data**: **NONE**
- **Privacy Risk**: None
- **License**: Generated for MedTwinAI demo/research

## Limitations
- **NOT REAL DATA**: No actual patient records
- **No Imaging Data**: CXR findings (critical for pneumonia Dx) not included
- **Distribution Approximation**: Marginals only; correlations NOT modeled
- **Target Validity**: Clinical gestalt approximation, not confirmed radiologic/clinical Dx
- **No Etiology**: Viral/bacterial/fungal distinction not modeled

## Intended Use
- **DEMONSTRATION / PROTOTYPE ONLY**
- Model architecture testing
- Pipeline development

## Not Suitable For
- **ANY CLINICAL USE**
- Performance benchmarking
- Clinical validation
- Regulatory submissions