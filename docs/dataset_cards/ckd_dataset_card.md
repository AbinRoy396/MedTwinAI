# Chronic Kidney Disease (Synthetic) Dataset Card

> **Historical record.** This card describes a superseded experiment. Claims and metrics below do not apply to the academic release. See the [active index](README.md).

## Dataset Overview
- **Name**: Synthetic CKD Training Dataset
- **Source**: Programmatically generated (no real patient data)
- **Reference Distribution**: UCI Chronic Kidney Disease Dataset statistics
- **Version**: v1.0 (generated for MedTwinAI demo)

## Generation Method
- **Type**: **FULLY SYNTHETIC / REALISTIC-SYNTHETIC**
- **Method**: Features sampled from parametric distributions matching published UCI CKD dataset descriptive statistics
- **Target Generation**: Logistic regression model with clinically-informed coefficients
- **Sample Size**: 400 records
- **Seed**: np.random.seed(42) for reproducibility

## Variables (24 Features)
| Feature | Type | Description | Generation Distribution |
|---------|------|-------------|------------------------|
| age | Continuous | Age (years) | Normal(50, 15), clipped [2, 90] |
| bp | Continuous | Blood pressure (mmHg) | Normal(80, 15), clipped [50, 180] |
| sg | Categorical | Specific gravity | Choice: 1.005, 1.010, 1.015, 1.020, 1.025 |
| al | Ordinal | Albumin (0-5) | Choice with probs: [0.6, 0.15, 0.1, 0.08, 0.05, 0.02] |
| su | Ordinal | Sugar (0-5) | Choice with probs: [0.7, 0.15, 0.08, 0.04, 0.02, 0.01] |
| rbc | Binary | Red blood cells | Choice: normal (0.9), abnormal (0.1) |
| pc | Binary | Pus cells | Choice: normal (0.85), abnormal (0.15) |
| pcc | Binary | Pus cell clumps | Choice: present (0.1), notpresent (0.9) |
| ba | Binary | Bacteria | Choice: present (0.15), notpresent (0.85) |
| bgr | Continuous | Blood glucose random (mg/dl) | Normal(120, 40), clipped [22, 490] |
| bu | Continuous | Blood urea (mg/dl) | Normal(50, 30), clipped [1.5, 390] |
| sc | Continuous | Serum creatinine (mg/dl) | LogNormal(0.5, 1), clipped [0.4, 76] |
| sod | Continuous | Sodium (mEq/L) | Normal(138, 5), clipped [4.5, 163] |
| pot | Continuous | Potassium (mEq/L) | Normal(4.5, 0.8), clipped [2.5, 47] |
| hemo | Continuous | Hemoglobin (g/dl) | Normal(13, 2.5), clipped [3.1, 17.8] |
| pcv | Continuous | Packed cell volume (%) | Normal(40, 8), clipped [9, 54] |
| wc | Continuous | WBC count (/cumm) | Normal(7800, 2500), clipped [2200, 26400] |
| rc | Continuous | RBC count (millions/cmm) | Normal(4.5, 0.8), clipped [2.1, 7.9] |
| htn | Binary | Hypertension | Choice: yes (0.4), no (0.6) |
| dm | Binary | Diabetes mellitus | Choice: yes (0.35), no (0.65) |
| cad | Binary | Coronary artery disease | Choice: yes (0.15), no (0.85) |
| appet | Binary | Appetite | Choice: good (0.75), poor (0.25) |
| pe | Binary | Pedal edema | Choice: yes (0.1), no (0.9) |
| ane | Binary | Anemia | Choice: yes (0.2), no (0.8) |

## Target Variable
- **Name**: target
- **Type**: Binary
- **Generation**: Logistic model with clinical coefficients:
  - logit = -5 + 0.03*age + 0.02*bp + 0.5*(sg-1.01)*100 + 0.4*al + 0.3*su + ...
- **Class Balance**: ~37.5% positive (150/400), enforced by setting first 150 then shuffling

## Data Quality
- **Missing Values**: None (synthetic generation)
- **Outliers**: Clipped at physiologically plausible bounds
- **Consistency**: All categorical encodings internally consistent

## Ethical/Legal
- **Real Patient Data**: **NONE**
- **Privacy Risk**: None (no real individuals)
- **Consent**: Not applicable
- **License**: Generated for MedTwinAI; free for demo/research use

## Limitations
- **NOT REAL DATA**: No actual patient records
- **Distribution Approximation**: Marginal distributions matched; joint distributions/feature correlations NOT modeled
- **Target Validity**: Generated target reflects assumed clinical relationships, not observed outcomes
- **No Temporal Component**: Cross-sectional only
- **No Measurement Error**: Synthetic data lacks real-world noise, missingness patterns
- **Population**: No specific demographic representation

## Intended Use
- **DEMONSTRATION / PROTOTYPE ONLY**
- Model architecture testing
- Pipeline development
- Educational purposes

## Not Suitable For
- **ANY CLINICAL USE**
- Performance benchmarking (results not generalizable)
- Clinical validation studies
- Regulatory submissions
- Any decision-making affecting real patients