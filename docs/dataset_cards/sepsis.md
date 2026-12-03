# Sepsis Dataset Card

**Active registry evidence status:** `synthetic_demo`.

## Dataset Overview
- **Name**: Clinical Sepsis Criteria (synthetic, qSOFA/Sepsis-3 inspired)
- **Source**: **SYNTHETIC DATA ONLY** - Generated from sepsis clinical criteria
- **Data Source**: No real ICU cohort - features based on Sepsis-3 definitions
- **License**: Synthetic demo - no clinical validity

## Data Characteristics
| Attribute | Value |
|-----------|-------|
| **Samples** | 500 (synthetic) |
| **Features** | 10 clinical variables |
| **Target** | Binary: 0 = No sepsis, 1 = Sepsis |
| **Class Balance** | ~24% sepsis |

## Features
| Feature | Type | Range/Values | Description |
|---------|------|--------------|-------------|
| age | Continuous | 18-100 | Age in years |
| temperature | Continuous | 35-41.5 | Body temperature (°C) |
| heart_rate | Continuous | 50-160 | Heart rate (bpm) |
| respiratory_rate | Continuous | 10-50 | Respiratory rate (breaths/min) |
| wbc_count | Continuous | 1-50k | White blood cell count |
| oxygen_saturation | Continuous | 70-100 | SpO₂ (%) |
| map | Continuous | 40-130 | Mean arterial pressure (mmHg) |
| lactate | Continuous | 0.5-20 | Serum lactate (mmol/L) |
| sepsis_history | Binary | 0/1 | Prior sepsis episode |
| immunocompromised | Binary | 0/1 | Immunosuppressed state |

## Data Quality Notes
- **NO REAL PATIENT DATA** - Entirely synthetic
- **Generated from**: qSOFA + clinical gestalt probability model
- **No SOFA score** - Full SOFA components (GCS, platelets, bilirubin, creatinine, vasopressors) absent
- **No infection source** - Pneumonia, UTI, abdominal, bacteremia not distinguished
- **No microbiology** - Blood cultures, pathogen ID, sensitivities absent
- **No treatment data** - Antibiotics, fluids, vasopressors, ICU admission not tracked
- **Single timepoint** - Sepsis is dynamic; serial measurements critical

## Intended Use
- **DEMO/EDUCATIONAL ONLY**
- **API integration testing**
- **EXPLICITLY NOT FOR ANY CLINICAL USE**

## Limitations
1. **SYNTHETIC ONLY** - Zero clinical validity
2. **AUC = 0.46** - **WORSE THAN RANDOM GUESSING**
3. **F1 = 0.0** - Complete failure to identify sepsis cases
4. **No Sepsis-3 compliance** - Missing infection suspicion + SOFA ≥2
5. **No septic shock definition** - Vasopressor need + lactate >2 not captured
6. **No time-series** - Sepsis evolves; single snapshot inadequate
7. **No mortality outcome** - 28-day mortality, hospital LOS absent

## Model Performance (Synthetic Test)
- **AUC**: 0.46 (**worse than random**)
- **Accuracy**: 0.65
- **F1**: 0.00 (complete failure on positive class)

## Ethical Warning - PATIENT SAFETY RISK
**USE FOR REAL PATIENTS IS DANGEROUS AND UNACCEPTABLE**
- Sepsis requires IMMEDIATE recognition (hour-1 bundle)
- False negatives = missed sepsis = preventable death
- False positives = antibiotic overuse, alert fatigue
- No model can replace clinical gestalt + serial assessment
- **This model must never be used in any clinical workflow**

---
*Dataset card follows MLCommons Croissant format principles. Last updated: 2025.*