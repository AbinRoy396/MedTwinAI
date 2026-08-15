# Chronic Kidney Disease (CKD) Dataset Card

## Dataset Overview
- **Name**: UCI Chronic Kidney Disease Dataset (structure only)
- **Source**: UCI Machine Learning Repository
- **URL**: https://archive.ics.uci.edu/ml/datasets/Chronic_Kidney_Disease
- **Data Source**: **SYNTHETIC DATA ONLY** - Generated to match UCI feature structure
- **License**: Synthetic demo - no clinical validity

## Data Characteristics
| Attribute | Value |
|-----------|-------|
| **Samples** | 400 (synthetic) |
| **Features** | 24 clinical/lab variables |
| **Target** | Binary: ckd / notckd |
| **Class Balance** | ~37.5% CKD, ~62.5% not CKD |

## Features
| Feature | Type | Range/Values | Description |
|---------|------|--------------|-------------|
| age | Continuous | 2-90 | Age in years |
| bp | Continuous | 50-180 | Blood pressure (mmHg) |
| sg | Categorical | 1.005, 1.010, 1.015, 1.020, 1.025 | Specific gravity |
| al | Ordinal | 0-5 | Albumin |
| su | Ordinal | 0-5 | Sugar |
| rbc | Binary | normal/abnormal | Red blood cells |
| pc | Binary | normal/abnormal | Pus cells |
| pcc | Binary | present/notpresent | Pus cell clumps |
| ba | Binary | present/notpresent | Bacteria |
| bgr | Continuous | 22-490 | Blood glucose random (mg/dl) |
| bu | Continuous | 1.5-390 | Blood urea (mg/dl) |
| sc | Continuous | 0.4-76 | Serum creatinine (mg/dl) |
| sod | Continuous | 4.5-163 | Sodium (mEq/L) |
| pot | Continuous | 2.5-47 | Potassium (mEq/L) |
| hemo | Continuous | 3.1-17.8 | Hemoglobin (gms) |
| pcv | Continuous | 9-54 | Packed cell volume |
| wc | Continuous | 2200-26400 | WBC count (cells/cumm) |
| rc | Continuous | 2.1-7.9 | RBC count (millions/cmm) |
| htn | Binary | yes/no | Hypertension |
| dm | Binary | yes/no | Diabetes mellitus |
| cad | Binary | yes/no | Coronary artery disease |
| appet | Binary | good/poor | Appetite |
| pe | Binary | yes/no | Pedal edema |
| ane | Binary | yes/no | Anemia |

## Data Quality Notes
- **NO REAL PATIENT DATA** - Entirely synthetic
- **Generated from**: Marginal distributions and clinical heuristics, not real joint distributions
- **No temporal data** - Single timepoint only
- **Missing key CKD features**: eGFR, UACR, imaging, biopsy, etiology

## Intended Use
- **DEMO/EDUCATIONAL ONLY**
- **API integration testing**
- **EXPLICITLY NOT FOR ANY CLINICAL USE**

## Limitations
1. **SYNTHETIC ONLY** - Zero clinical validity
2. **AUC < 0.5** - Model performs worse than random guessing
3. **No real joint distributions** - Features generated independently
4. **Missing gold standards** - No measured eGFR, no albuminuria quantification
5. **No staging** - Binary target ignores KDIGO staging (G1-G5, A1-A3)
6. **No outcomes** - No progression, dialysis, mortality data

## Model Performance (Synthetic Test)
- **AUC**: 0.41 (worse than random)
- **Accuracy**: 0.74
- **F1**: 0.85 (misleading due to class imbalance)

## Ethical Warning
**USE OF THIS MODEL FOR REAL PATIENTS COULD CAUSE HARM**
- False negatives: Miss CKD requiring nephrology referral
- False positives: Unnecessary anxiety, testing, specialist burden
- No calibration for real-world prevalence

---
*Dataset card follows MLCommons Croissant format principles. Last updated: 2025.*