# Heart Disease Dataset Card

**Active registry evidence status:** `candidate_unvalidated`.

## Dataset Overview
- **Name**: UCI Cleveland Heart Disease Dataset
- **Source**: UCI Machine Learning Repository
- **URL**: https://archive.ics.uci.edu/ml/datasets/Heart+Disease
- **Version**: Original 1988 collection
- **License**: CC BY 4.0 (UCI default)

## Data Characteristics
| Attribute | Value |
|-----------|-------|
| **Samples** | 303 (after cleaning) |
| **Features** | 13 clinical variables |
| **Target** | Binary: 0 = no disease, 1 = disease (original 5-class severity binarized) |
| **Missing Values** | 6 records with missing `ca`/`thal` (marked as `?`) |
| **Class Balance** | ~55% healthy, ~45% disease |

## Features
| Feature | Type | Range/Values | Description |
|---------|------|--------------|-------------|
| age | Continuous | 29-77 | Age in years |
| sex | Binary | 0=Female, 1=Male | Biological sex |
| cp | Categorical (4) | 0=Typical angina, 1=Atypical, 2=Non-anginal, 3=Asymptomatic | Chest pain type |
| trestbps | Continuous | 94-200 | Resting blood pressure (mmHg) |
| chol | Continuous | 126-564 | Serum cholesterol (mg/dl) |
| fbs | Binary | 0=≤120, 1=>120 | Fasting blood sugar > 120 mg/dl |
| restecg | Categorical (3) | 0=Normal, 1=ST-T abnormality, 2=LVH | Resting ECG |
| thalach | Continuous | 71-202 | Max heart rate achieved |
| exang | Binary | 0=No, 1=Yes | Exercise induced angina |
| oldpeak | Continuous | 0-6.2 | ST depression exercise vs rest |
| slope | Categorical (3) | 0=Upsloping, 1=Flat, 2=Downsloping | Peak exercise ST slope |
| ca | Categorical (4) | 0-3 | Major vessels colored by fluoroscopy |
| thal | Categorical (4) | 0=Normal, 1=Fixed defect, 2=Reversible, 3=Unknown | Thalassemia |

## Preprocessing Applied
1. **Missing values**: `?` replaced with NaN → SimpleImputer (median)
2. **Scaling**: StandardScaler (mean=0, std=1)
3. **Target**: Original 5-class (0-4) binarized to 0 vs 1-4

## Data Quality Notes
- **Era**: Collected 1988 - clinical practice has changed (statins, PCI, etc.)
- **Population**: Primarily Caucasian, single-center (Cleveland Clinic)
- **Selection bias**: Referral population for cardiac catheterization
- **No modern biomarkers**: Troponin, BNP, CT angiography not available

## Intended Use
- **Demo/prototype only** - Not clinically validated
- **Educational** - Demonstrate API integration
- **Explicitly NOT for clinical decision making**

## Limitations
1. **Population bias** - Not representative of diverse populations
2. **Temporal bias** - 1988 data ≠ 2024 clinical reality
3. **Target simplification** - Binarization loses severity information
4. **No external validation** - Only internal train/test split
5. **Small sample size** - 303 samples limits generalizability

---
*Dataset card follows MLCommons Croissant format principles. Last updated: 2025.*