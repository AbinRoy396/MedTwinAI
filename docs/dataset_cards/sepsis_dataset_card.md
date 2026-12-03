# Sepsis (Synthetic) Dataset Card

> **Historical record.** This card describes a superseded experiment. Claims and metrics below do not apply to the academic release. See the [active index](README.md).

## Dataset Overview
- **Name**: Synthetic Sepsis Training Dataset
- **Source**: Programmatically generated (no real patient data)
- **Reference**: Sepsis-3 definitions, qSOFA, SOFA scores, ICU/ED literature
- **Version**: v1.0 (generated for MedTwinAI demo)

## Generation Method
- **Type**: **FULLY SYNTHETIC / REALISTIC-SYNTHETIC**
- **Method**: Features sampled from ICU/ED population distributions; target via qSOFA/SIRS/lactate informed logistic model
- **Sample Size**: 500 records
- **Seed**: np.random.seed(42) for reproducibility

## Variables (10 Features)
| Feature | Type | Description | Generation Distribution |
|---------|------|-------------|------------------------|
| age | Continuous | Age (years) | Normal(65, 18), clipped [18, 100] |
| temperature | Continuous | Temperature (°C) | Normal(38.5, 1.2), clipped [35, 41.5] |
| heart_rate | Continuous | Heart rate (bpm) | Normal(105, 20), clipped [50, 160] |
| respiratory_rate | Continuous | Respiratory rate (/min) | Normal(24, 6), clipped [10, 50] |
| wbc_count | Continuous | WBC count (/μL) | LogNormal(2.5, 0.7)*1000, clipped [1000, 50000] |
| oxygen_saturation | Continuous | SpO2 (%) | Normal(92, 5), clipped [70, 100] |
| map | Continuous | Mean arterial pressure (mmHg) | Normal(75, 15), clipped [40, 130] |
| lactate | Continuous | Lactate (mmol/L) | LogNormal(1, 1), clipped [0.5, 20] |
| sepsis_history | Binary | Prior sepsis | Choice: 1 (0.15), 0 (0.85) |
| immunocompromised | Binary | Immunocompromised | Choice: 1 (0.2), 0 (0.8) |

## Target Variable
- **Name**: target
- **Type**: Binary
- **Generation**: Logistic model incorporating qSOFA/SIRS/Sepsis-3:
  - logit = -5 + 0.02*age + 0.5*(temp>38.3) + 0.6*(HR>90) + 0.7*(RR>22) + 0.0003*WBC - 0.05*SpO2 - 0.03*MAP + 0.8*log(lactate) + 1.5*sepsis_hx + 0.8*immunocompromised
- **Class Balance**: ~24% positive (120/500), enforced then shuffled

## Data Quality
- **Missing Values**: None (synthetic)
- **Outliers**: Clipped at clinical bounds

## Ethical/Legal
- **Real Patient Data**: **NONE**
- **Privacy Risk**: None
- **License**: Generated for MedTwinAI demo/research

## Limitations
- **NOT REAL DATA**: No actual patient records
- **No Temporal Dynamics**: Sepsis evolves hourly; this is single timepoint
- **Distribution Approximation**: Marginals only; correlations NOT modeled
- **Target Validity**: Criteria approximation, not confirmed sepsis (blood culture + SOFA)
- **Missing Key Features**: Blood cultures, source identification, antibiotic timing, fluid balance, vasopressors, GCS, creatinine, bilirubin, platelets, PaO2/FiO2
- **Setting Ambiguity**: ICU vs ED vs ward populations differ significantly

## Intended Use
- **DEMONSTRATION / PROTOTYPE ONLY**
- Model architecture testing
- Pipeline development

## Not Suitable For
- **ANY CLINICAL USE** - Sepsis is time-critical; false negatives have severe consequences
- Sepsis screening (use validated tools: qSOFA, NEWS2, MEWS)
- Performance benchmarking
- Clinical validation
- Regulatory submissions