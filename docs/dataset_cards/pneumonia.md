# Pneumonia Dataset Card

**Active registry evidence status:** `candidate_unvalidated`.

**Active version 3.0.** This research model uses MedMNIST PneumoniaMNIST. See the [public benchmark setup](../../README.md#public-disease-benchmarks), [current evaluation report](../evaluation_reports/pneumonia.md), and [metrics](../../ai/models/public_disease_metrics.json). The sections below describe the historical synthetic version.


## Dataset Overview
- **Name**: Clinical Pneumonia Features (synthetic)
- **Source**: **SYNTHETIC DATA ONLY** - Generated from clinical feature definitions
- **Data Source**: No real dataset - features based on typical pneumonia presentation
- **License**: Synthetic demo - no clinical validity

## Data Characteristics
| Attribute | Value |
|-----------|-------|
| **Samples** | 500 (synthetic) |
| **Features** | 10 clinical variables |
| **Target** | Binary: 0 = No pneumonia, 1 = Pneumonia |
| **Class Balance** | ~36% pneumonia |

## Features
| Feature | Type | Range/Values | Description |
|---------|------|--------------|-------------|
| age | Continuous | 0-100 | Age in years |
| fever | Binary | 0/1 | Fever present |
| cough | Binary | 0/1 | Cough present |
| shortness_of_breath | Binary | 0/1 | Dyspnea present |
| oxygen_saturation | Continuous | 70-100 | SpO₂ (%) |
| chest_pain | Binary | 0/1 | Pleuritic chest pain |
| smoking | Binary | 0/1 | Current/former smoker |
| immunocompromised | Binary | 0/1 | Immunosuppressed state |
| wbc | Continuous | 2-30k | White blood cell count |
| crp | Continuous | 1-300 | C-reactive protein (mg/L) |

## Data Quality Notes
- **NO REAL PATIENT DATA** - Entirely synthetic
- **Generated from**: Clinical heuristics and literature-based probability models
- **No imaging** - Chest X-ray findings (consolidation, effusion) absent
- **No microbiology** - Sputum culture, blood culture, PCR not included
- **No severity scores** - CURB-65, PSI, SMART-COP not computed

## Intended Use
- **DEMO/EDUCATIONAL ONLY**
- **API integration testing**
- **EXPLICITLY NOT FOR ANY CLINICAL USE**

## Limitations
1. **SYNTHETIC ONLY** - Zero clinical validity
2. **AUC = 0.54** - Barely better than random
3. **F1 = 0.0** - Complete failure on positive class
4. **No gold standard** - No CXR confirmation, no radiologist review
5. **Binary symptoms** - Severity/duration not captured
6. **No pathogen differentiation** - Bacterial vs viral vs fungal not distinguished
7. **No treatment data** - Antibiotics, hospitalization, outcomes absent

## Model Performance (Synthetic Test)
- **AUC**: 0.54 (minimal discrimination)
- **Accuracy**: 0.62
- **F1**: 0.00 (complete failure on positive class)

## Ethical Warning
**USE FOR REAL PATIENTS COULD CAUSE HARM**
- Miss pneumonia requiring antibiotics/hospitalization
- Over-treat viral syndromes with antibiotics
- No severity assessment for ICU triage

---
*Dataset card follows MLCommons Croissant format principles. Last updated: 2025.*