# Stroke Risk Dataset Card

**Active registry evidence status:** `synthetic_demo`.

## Dataset Overview
- **Name**: Clinical Stroke Risk Factors (synthetic, CHADS₂-VASc inspired)
- **Source**: **SYNTHETIC DATA ONLY** - Generated from stroke risk factor literature
- **Data Source**: No real cohort - features based on established risk factors
- **License**: Synthetic demo - no clinical validity

## Data Characteristics
| Attribute | Value |
|-----------|-------|
| **Samples** | 500 (synthetic) |
| **Features** | 10 clinical variables |
| **Target** | Binary: 0 = No stroke, 1 = Stroke |
| **Class Balance** | ~19% stroke |

## Features
| Feature | Type | Range/Values | Description |
|---------|------|--------------|-------------|
| age | Continuous | 18-100 | Age in years |
| bmi | Continuous | 15-50 | Body mass index |
| systolic_bp | Continuous | 90-220 | Systolic BP (mmHg) |
| smoking | Binary | 0/1 | Current smoker |
| diabetes | Binary | 0/1 | Diabetes mellitus |
| heart_disease | Binary | 0/1 | Coronary artery disease / HF |
| exercise | Binary | 0/1 | Regular physical activity |
| family_history | Binary | 0/1 | Family history of stroke |
| atrial_fib | Binary | 0/1 | Atrial fibrillation |
| cholesterol | Continuous | 100-400 | Total cholesterol (mg/dl) |

## Data Quality Notes
- **NO REAL PATIENT DATA** - Entirely synthetic
- **Generated from**: CHADS₂-VASc coefficient-inspired logistic model
- **No imaging** - MRI/CT findings (infarcts, microbleeds) absent
- **No vascular imaging** - Carotid ultrasound, MRA/CTA not included
- **No prior TIA/stroke** - History of cerebrovascular events not captured
- **No anticoagulation status** - OAC use not tracked

## Intended Use
- **DEMO/EDUCATIONAL ONLY**
- **API integration testing**
- **EXPLICITLY NOT FOR ANY CLINICAL USE**

## Limitations
1. **SYNTHETIC ONLY** - Zero clinical validity
2. **AUC = 0.52** - Barely better than random
3. **High accuracy/F1 but low AUC** - Threshold-dependent metrics misleading
4. **No time-to-event** - Binary ignores timing (crucial for stroke)
5. **Missing major risk factors**: Prior stroke/TIA, carotid stenosis, PFO, hypercoagulable states
6. **No stroke subtyping** - Ischemic vs hemorrhagic vs TIA not distinguished
7. **No outcome data** - mRS, mortality, recurrence not captured

## Model Performance (Synthetic Test)
- **AUC**: 0.52 (minimal discrimination)
- **Accuracy**: 0.88 (misleading due to class imbalance)
- **F1**: 0.94 (misleading due to class imbalance)

## Ethical Warning
**USE FOR REAL PATIENTS COULD CAUSE HARM**
- Miss AF patients needing anticoagulation
- False reassurance in high-risk patients
- No decision support for acute stroke triage

---
*Dataset card follows MLCommons Croissant format principles. Last updated: 2025.*