# CKD Dataset Card

**Active registry evidence status:** `candidate_unvalidated`.

**Active version 3.0.** This research model uses UCI Chronic Kidney Disease. See the [public benchmark setup](../../README.md#public-disease-benchmarks), [current evaluation report](../evaluation_reports/ckd.md), and [metrics](../../ai/models/public_disease_metrics.json). The sections below describe the historical synthetic version.


## Dataset Overview
- **Name**: Chronic Kidney Disease Dataset (synthetic, CKD-EPI inspired)
- **Source**: **SYNTHETIC DATA ONLY** - Generated from CKD risk factor literature
- **Data Source**: No real cohort - features based on KDIGO guidelines and CKD-EPI equation variables
- **License**: Synthetic demo - no clinical validity

## Data Characteristics
| Attribute | Value |
|-----------|-------|
| **Samples** | 500 (synthetic) |
| **Features** | 10 clinical/lab variables |
| **Target** | Binary: 0 = No CKD (eGFR ≥60), 1 = CKD (eGFR <60) |
| **Class Balance** | ~22% CKD |

## Features
| Feature | Type | Range/Values | Description |
|---------|------|--------------|-------------|
| age | Continuous | 18-100 | Age in years |
| gender | Binary | 0=Female, 1=Male | Biological sex |
| systolic_bp | Continuous | 90-220 | Systolic BP (mmHg) |
| diastolic_bp | Continuous | 50-130 | Diastolic BP (mmHg) |
| diabetes | Binary | 0/1 | Diabetes mellitus |
| cardiovascular_disease | Binary | 0/1 | CVD history |
| hemoglobin | Continuous | 7-18 | Hemoglobin (g/dL) |
| albumin | Continuous | 2.0-5.5 | Serum albumin (g/dL) |
| bun | Continuous | 5-100 | Blood urea nitrogen (mg/dL) |
| serum_creatinine | Continuous | 0.5-15 | Serum creatinine (mg/dL) |

## Preprocessing Applied
1. **Missing values**: None in synthetic data (would use SimpleImputer median)
2. **Scaling**: StandardScaler
3. **Target derivation**: eGFR calculated via CKD-EPI equation, then binarized at 60 mL/min/1.73m²

## Data Quality Notes
- **NO REAL PATIENT DATA** - Entirely synthetic
- **Generated from**: KDIGO risk factor distributions and CKD-EPI equation simulations
- **No eGFR trajectory** - Single timepoint only, no slope/decline rate
- **No albuminuria** - UACR/ACR not included (major CKD staging gap)
- **No etiology** - Diabetic, hypertensive, glomerular, polycystic not distinguished
- **No medication data** - ACEi/ARB, SGLT2i, diuretic use absent

## Intended Use
- **DEMO/EDUCATIONAL ONLY**
- **API integration testing**
- **EXPLICITLY NOT FOR ANY CLINICAL USE**

## Limitations
1. **SYNTHETIC ONLY** - Zero clinical validity
2. **AUC ≈ 0.51** - Barely better than random
3. **No albuminuria** - Cannot stage CKD per KDIGO (requires ACR)
2. **Single eGFR** - KDIGO requires 3 months of values for diagnosis
3. **No etiology** - Management differs by cause (diabetic vs. hypertensive vs. glomerular)
4. **No medication effects** - RAAS inhibition, SGLT2i dramatically alter progression
5. **No outcomes** - Dialysis, transplant, mortality, AKI episodes absent

## Model Performance (Synthetic Test)
- **AUC**: 0.51 (minimal discrimination)
- **Accuracy**: 0.78 (misleading due to class imbalance)
- **F1**: 0.00 (complete failure on positive class)

## Ethical Warning
**USE FOR REAL PATIENTS COULD CAUSE HARM**
- Miss CKD requiring nephrology referral
- Miss albuminuric patients needing SGLT2i/RAAS blockade
- False reassurance delays nephroprotective care

---
*Dataset card follows MLCommons Croissant format principles. Last updated: 2025.*