# Diabetes Dataset Card

**Active registry evidence status:** `candidate_unvalidated`.

**Active version 3.0.** This research model uses OpenML Pima Indians Diabetes (dataset 37). See the [public benchmark setup](../../README.md#public-disease-benchmarks), [current evaluation report](../evaluation_reports/diabetes.md), and [metrics](../../ai/models/public_disease_metrics.json). The sections below describe the historical synthetic version.


## Dataset Overview
- **Name**: Pima Indians Diabetes Dataset
- **Source**: UCI Machine Learning Repository (originally from National Institute of Diabetes and Digestive and Kidney Diseases)
- **URL**: https://archive.ics.uci.edu/ml/datasets/Pima+Indians+Diabetes
- **Version**: Original 1990 collection
- **License**: UCI default (CC BY 4.0)

## Data Characteristics
| Attribute | Value |
|-----------|-------|
| **Samples** | 768 |
| **Features** | 8 clinical variables |
| **Target** | Binary: 0 = No diabetes, 1 = Diabetes (WHO criteria) |
| **Missing Values** | Physiologically impossible zeros in glucose, BP, skin, insulin, BMI |
| **Class Balance** | ~65% non-diabetic, ~35% diabetic |

## Features
| Feature | Type | Range/Values | Description |
|---------|------|--------------|-------------|
| pregnancies | Integer | 0-17 | Number of pregnancies |
| glucose | Continuous | 44-199* | Plasma glucose 2hr OGTT (mg/dl) |
| blood_pressure | Continuous | 24-122* | Diastolic BP (mmHg) |
| skin_thickness | Continuous | 7-99* | Triceps skinfold (mm) |
| insulin | Continuous | 14-846* | 2-hr serum insulin (mu U/ml) |
| bmi | Continuous | 18-67* | Body mass index (kg/m²) |
| diabetes_pedigree | Continuous | 0.078-2.42 | Diabetes pedigree function |
| age | Integer | 21-81 | Age in years |

*Many records have value=0 which is physiologically impossible (missing data indicator)

## Preprocessing Applied
1. **Zero handling**: Values of 0 in glucose, BP, skin, insulin, BMI treated as missing → SimpleImputer (median)
2. **Scaling**: StandardScaler
3. **No feature engineering** - Used raw features

## Data Quality Notes
- **Population**: Pima Indian women ≥21 years, living near Phoenix, Arizona
- **Ethnic homogeneity**: Single Native American population
- **Selection criteria**: Community-based screening, not hospital-based
- **Era**: Early 1990s - diagnostic criteria and treatments differ from current

## Intended Use
- **Demo/prototype only** - Not clinically validated for general populations
- **Educational** - Demonstrate API integration
- **Explicitly NOT for clinical decision making outside Pima population**

## Limitations
1. **Population specificity** - Results NOT generalizable to other ethnicities
2. **Missing real data in training** - Current model trained on SYNTHETIC data mimicking Pima statistics
3. **Zero-value problem** - ~5% missing per feature, imputed not measured
3. **No HbA1c** - Gold standard diagnostic not in dataset
4. **No family history detail** - Pedigree function is proxy only
5. **Small sample** - 768 samples limits complex model training

## Current Model Status
- **Training data**: SYNTHETIC (generated to match Pima summary statistics)
- **Label**: `synthetic-demo`
- **AUC on synthetic test**: ~0.55 (non-discriminative)
- **Real Pima data**: NOT used in current model artifacts

---
*Dataset card follows MLCommons Croissant format principles. Last updated: 2025.*