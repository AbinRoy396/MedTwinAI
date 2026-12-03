# Liver Disease (Synthetic) Dataset Card

> **Historical record.** This card describes a superseded experiment. Claims and metrics below do not apply to the academic release. See the [active index](README.md).

## Dataset Overview
- **Name**: Synthetic Liver Disease Training Dataset
- **Source**: Programmatically generated (no real patient data)
- **Reference Distribution**: Indian Liver Patient Dataset (UCI) statistics
- **Version**: v1.0 (generated for MedTwinAI demo)

## Generation Method
- **Type**: **FULLY SYNTHETIC / REALISTIC-SYNTHETIC**
- **Method**: Features sampled from parametric distributions matching published Indian Liver Patient dataset statistics
- **Target Generation**: Logistic regression with clinically-informed coefficients
- **Sample Size**: 583 records (matching original dataset size)
- **Seed**: np.random.seed(42) for reproducibility

## Variables (10 Features)
| Feature | Type | Description | Generation Distribution |
|---------|------|-------------|------------------------|
| age | Continuous | Age (years) | Normal(40, 14), clipped [4, 90] |
| gender | Binary | Gender | Choice: Male (0.7), Female (0.3) |
| total_bilirubin | Continuous | Total bilirubin (mg/dl) | LogNormal(0, 1), clipped [0.4, 75] |
| direct_bilirubin | Continuous | Direct bilirubin (mg/dl) | LogNormal(-1, 1), clipped [0.1, 19] |
| alkaline_phosphotase | Continuous | Alkaline phosphatase (U/L) | LogNormal(5, 0.8), clipped [63, 2110] |
| sgpt | Continuous | SGPT/ALT (U/L) | LogNormal(3.5, 1), clipped [10, 2580] |
| sgot | Continuous | SGOT/AST (U/L) | LogNormal(3.5, 1), clipped [10, 4920] |
| total_proteins | Continuous | Total proteins (g/dl) | Normal(6.8, 0.8), clipped [2.7, 9.6] |
| albumin | Continuous | Albumin (g/dl) | Normal(3.3, 0.6), clipped [0.9, 5.5] |
| ag_ratio | Continuous | A/G ratio | Normal(0.95, 0.25), clipped [0.3, 2.8] |

## Target Variable
- **Name**: target
- **Type**: Binary
- **Generation**: Logistic model:
  - logit = -4 + 0.02*age + 0.5*(Male) + 0.8*log(TB) + 0.6*log(DB) + 0.001*ALP + 0.002*SGPT + 0.002*SGOT - 0.5*TP - 0.8*ALB + 0.5*AG
- **Class Balance**: ~29% positive (167/583), enforced then shuffled

## Data Quality
- **Missing Values**: None (synthetic)
- **Outliers**: Clipped at literature-reported bounds
- **Consistency**: Internally consistent encodings

## Ethical/Legal
- **Real Patient Data**: **NONE**
- **Privacy Risk**: None
- **Consent**: Not applicable
- **License**: Generated for MedTwinAI demo/research

## Limitations
- **NOT REAL DATA**: No actual patient records
- **Distribution Approximation**: Marginals only; correlations NOT modeled
- **Target Validity**: Assumed clinical relationships, not observed outcomes
- **Population**: Indian cohort statistics approximated; no demographic diversity
- **No Temporal/Longitudinal Data**

## Intended Use
- **DEMONSTRATION / PROTOTYPE ONLY**
- Model architecture testing
- Pipeline development

## Not Suitable For
- **ANY CLINICAL USE**
- Performance benchmarking
- Clinical validation
- Regulatory submissions