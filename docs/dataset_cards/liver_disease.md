# Liver Disease Dataset Card

**Active registry evidence status:** `candidate_unvalidated`.

**Active version 3.0.** This research model uses UCI Indian Liver Patient Dataset. See the [public benchmark setup](../../README.md#public-disease-benchmarks), [current evaluation report](../evaluation_reports/liver_disease.md), and [metrics](../../ai/models/public_disease_metrics.json). The sections below describe the historical synthetic version.


## Dataset Overview
- **Name**: Indian Liver Patient Dataset (ILPD) structure only
- **Source**: UCI Machine Learning Repository
- **URL**: https://archive.ics.uci.edu/ml/datasets/ILPD+(Indian+Liver+Patient+Dataset)
- **Data Source**: **SYNTHETIC DATA ONLY** - Generated to match ILPD feature structure
- **License**: Synthetic demo - no clinical validity

## Data Characteristics
| Attribute | Value |
|-----------|-------|
| **Samples** | 583 (synthetic) |
| **Features** | 10 clinical/lab variables |
| **Target** | Binary: 1 = Liver disease, 2 = No disease (original) |
| **Class Balance** | ~29% liver disease |

## Features
| Feature | Type | Range/Values | Description |
|---------|------|--------------|-------------|
| age | Continuous | 4-90 | Age in years |
| gender | Binary | Male/Female | Biological sex |
| total_bilirubin | Continuous | 0.4-75 | Total bilirubin (mg/dl) |
| direct_bilirubin | Continuous | 0.1-19 | Direct bilirubin (mg/dl) |
| alkaline_phosphotase | Continuous | 63-2110 | Alkaline phosphatase (IU/L) |
| sgpt (ALT) | Continuous | 10-2580 | Alanine aminotransferase (IU/L) |
| sgot (AST) | Continuous | 10-4920 | Aspartate aminotransferase (IU/L) |
| total_proteins | Continuous | 2.7-9.6 | Total proteins (g/dl) |
| albumin | Continuous | 0.9-5.5 | Albumin (g/dl) |
| ag_ratio | Continuous | 0.3-2.8 | Albumin/Globulin ratio |

## Data Quality Notes
- **NO REAL PATIENT DATA** - Entirely synthetic
- **Generated from**: Log-normal distributions fitted to published summary statistics
- **No etiology** - Viral (HBV/HCV), alcohol, NAFLD, autoimmune not distinguished
- **No imaging/biopsy** - Ultrasound, FibroScan, histology not included
- **No severity staging** - Child-Pugh, MELD, fibrosis stage absent

## Intended Use
- **DEMO/EDUCATIONAL ONLY**
- **API integration testing**
- **EXPLICITLY NOT FOR ANY CLINICAL USE**

## Limitations
1. **SYNTHETIC ONLY** - Zero clinical validity
2. **AUC ≈ 0.5** - No discriminative ability
3. **F1 = 0.0** - Complete failure to identify positive class
4. **No viral markers** - HBsAg, anti-HCV, HBV DNA, HCV RNA missing
5. **No alcohol quantification** - AUDIT score, drinks/week absent
6. **No metabolic context** - BMI, diabetes, lipids, waist circumference missing
7. **Single ethnicity bias** - Based on North Indian population structure

## Model Performance (Synthetic Test)
- **AUC**: 0.50 (no discrimination)
- **Accuracy**: 0.71
- **F1**: 0.00 (complete failure on positive class)

## Ethical Warning
**USE FOR REAL PATIENTS COULD CAUSE HARM**
- Miss cirrhosis requiring HCC surveillance
- Miss NAFLD/NASH requiring lifestyle intervention
- False reassurance from "low risk" prediction

---
*Dataset card follows MLCommons Croissant format principles. Last updated: 2025.*