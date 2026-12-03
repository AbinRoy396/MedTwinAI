# Heart Disease Dataset Card

> **Historical record.** This card describes a superseded experiment. Claims and metrics below do not apply to the academic release. See the [active index](README.md).

## Dataset Overview
- **Name**: Combined Heart Disease Dataset (Cleveland + UCI)
- **Source**: UCI Machine Learning Repository
- **Version**: Combined from multiple UCI heart disease datasets
- **License**: UCI Repository terms (academic/non-commercial use)

## Data Collection
- **Primary Source**: Cleveland Clinic Foundation (303 patients)
- **Supplementary**: Hungarian Institute of Cardiology (294 patients), University Hospital Zurich (123 patients), VA Long Beach (200 patients)
- **Collection Period**: 1988-1990 (Cleveland)
- **Setting**: Cardiac catheterization laboratories

## Cohort Characteristics
- **Total N**: ~920 combined (303 Cleveland + others)
- **Inclusion**: Patients referred for cardiac catheterization
- **Exclusion**: None documented in original repository
- **Demographics**: Primarily male (~68%), mean age ~54 years
- **Geography**: US (Cleveland, Long Beach), Europe (Budapest, Zurich)

## Variables
| Feature | Type | Description | Range/Categories |
|---------|------|-------------|------------------|
| age | Continuous | Age in years | 29-77 |
| sex | Binary | Sex | 0=Female, 1=Male |
| cp | Categorical | Chest pain type | 1=Typical angina, 2=Atypical, 3=Non-anginal, 4=Asymptomatic |
| trestbps | Continuous | Resting BP (mmHg) | 94-200 |
| chol | Continuous | Serum cholesterol (mg/dl) | 126-564 |
| fbs | Binary | Fasting blood sugar >120 mg/dl | 0=No, 1=Yes |
| restecg | Categorical | Resting ECG | 0=Normal, 1=ST-T abnormality, 2=LVH |
| thalach | Continuous | Max heart rate achieved | 71-202 |
| exang | Binary | Exercise induced angina | 0=No, 1=Yes |
| oldpeak | Continuous | ST depression | 0-6.2 |
| slope | Categorical | ST segment slope | 1=Upsloping, 2=Flat, 3=Downsloping |
| ca | Categorical | Major vessels (fluoroscopy) | 0-3 |
| thal | Categorical | Thalassemia | 3=Normal, 6=Fixed defect, 7=Reversible defect |

## Target Variable
- **Name**: target
- **Type**: Binary (originally 0-4, binarized)
- **Definition**: 0 = No significant stenosis (<50%), 1 = Significant stenosis (≥50% in any major vessel)
- **Original encoding**: 0=Normal, 1,2,3,4=Disease severity
- **Binarization**: (target > 0).astype(int)

## Data Quality
- **Missing Values**: Present in original (marked as '?')
  - ca: 4 missing (Cleveland)
  - thal: 2 missing (Cleveland)
- **Handling**: Median imputation for continuous, mode for categorical
- **Outliers**: Not systematically addressed in original

## Ethical/Legal
- **IRB**: Original studies had institutional approval
- **Consent**: Not documented for repository release
- **De-identification**: No direct identifiers in repository version
- **Use Restrictions**: Academic/non-commercial per UCI terms

## Limitations
- **Era**: Data from 1988-1990; practice patterns, demographics, treatments differ today
- **Selection Bias**: Only catheterization-referred patients (higher pre-test probability)
- **Geographic**: Primarily US/Europe; limited global representation
- **Demographics**: Male-predominant; limited racial/ethnic diversity documented
- **No Temporal Data**: Single timepoint; no longitudinal follow-up

## Intended Use
- Training heart disease risk prediction models
- Benchmarking ML methods for cardiovascular risk
- Educational purposes

## Not Suitable For
- Clinical decision-making without external validation
- Populations not represented in source data
- Pediatric, pregnant, or non-catheterization populations