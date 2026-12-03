# Diabetes (Pima Indians) Dataset Card

> **Historical record.** This card describes a superseded experiment. Claims and metrics below do not apply to the academic release. See the [active index](README.md).

## Dataset Overview
- **Name**: Pima Indians Diabetes Dataset
- **Source**: UCI Machine Learning Repository / National Institute of Diabetes and Digestive and Kidney Diseases (NIDDK)
- **Version**: Original 1988-1990 collection
- **License**: UCI Repository terms

## Data Collection
- **Source**: Pima Indian population near Phoenix, Arizona
- **Collection Period**: 1988-1990
- **Setting**: Community-based epidemiological study
- **Inclusion**: Female, ≥21 years, Pima Indian heritage
- **Exclusion**: Male, non-Pima, <21 years

## Cohort Characteristics
- **Total N**: 768
- **Sex**: 100% Female
- **Ethnicity**: 100% Pima Indian
- **Age Range**: 21-81 years (mean ~33)
- **Geography**: Gila River Indian Community, Arizona, USA

## Variables
| Feature | Type | Description | Range |
|---------|------|-------------|-------|
| pregnancies | Continuous | Number of pregnancies | 0-17 |
| glucose | Continuous | Plasma glucose (2hr OGTT) | 44-199 (0=missing) |
| blood_pressure | Continuous | Diastolic BP (mmHg) | 24-122 (0=missing) |
| skin_thickness | Continuous | Triceps skinfold (mm) | 7-99 (0=missing) |
| insulin | Continuous | 2hr serum insulin (mu U/ml) | 14-846 (0=missing) |
| bmi | Continuous | Body mass index (kg/m²) | 18-67 (0=missing) |
| diabetes_pedigree | Continuous | Diabetes pedigree function | 0.078-2.42 |
| age | Continuous | Age (years) | 21-81 |

## Target Variable
- **Name**: Outcome
- **Type**: Binary
- **Definition**: 0 = Non-diabetic, 1 = Diabetic (per WHO criteria: 2hr glucose ≥200 mg/dl or on treatment)
- **Prevalence**: ~35% (268/768)

## Data Quality
- **Missing Values**: Encoded as physiologically impossible zeros
  - Glucose: 5 zeros
  - Blood pressure: 35 zeros
  - Skin thickness: 227 zeros
  - Insulin: 374 zeros
  - BMI: 11 zeros
- **Handling**: Median imputation for zeros
- **Note**: High missingness in insulin (49%) and skin thickness (30%)

## Ethical/Legal
- **IRB**: NIDDK institutional approval
- **Community Consent**: Pima Indian community oversight
- **De-identification**: No direct identifiers
- **Use Restrictions**: Academic/non-commercial; community data sovereignty considerations

## Limitations
- **Population Specificity**: Pima Indian women only - highest known T2D prevalence population
- **Sex Bias**: No male data
- **Ethnic Bias**: Single ethnic group with unique genetic/environmental risk factors
- **Era**: 1988-1990 data; diagnostic criteria, treatments, environment changed
- **Missing Data Pattern**: Zeros may be informative (not missing at random)
- **No Temporal Data**: Cross-sectional; no longitudinal follow-up

## Intended Use
- Benchmarking ML for diabetes prediction
- Understanding population-specific risk factors
- Educational purposes

## Not Suitable For
- General population diabetes screening
- Male patients
- Non-Pima ethnic groups
- Clinical decision-making without population-specific validation
- Pediatric use