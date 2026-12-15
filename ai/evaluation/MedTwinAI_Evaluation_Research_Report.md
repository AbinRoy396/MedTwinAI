# MedTwinAI model evaluation

## Active model results

| Disease | Version | Validation n | Test n | Test accuracy | Test macro F1 |
|---|---|---:|---:|---:|---:|
| CKD | 3.0 | N/A | 100 | 99.00% | 98.94% |
| Diabetes | 3.0 | N/A | 192 | 71.88% | 70.96% |
| Heart Disease | 3.0 | N/A | 293 | 80.20% | 78.82% |
| Liver Disease | 3.0 | N/A | 143 | 67.13% | 66.34% |
| Pneumonia | 3.0 | 516 | 624 | 87.34% | 85.63% |
| Sepsis | 1.0 | N/A | 100 | 65.00% | 39.39% |
| Stroke | 1.0 | N/A | 100 | 88.00% | 46.81% |

## Analysis

### Interpretation

Public, historical and synthetic benchmark results describe the listed cohorts and models. Clinical validation requires intended-use populations, prospective evidence and workflow assessment.

### Validation design

CKD, Diabetes and Liver use training-only five-fold cross-validation v1 at fixed 0.5. Each fold refits preprocessing. The release uses a separately selected threshold, so these CV scores cannot be subtracted from Test scores to estimate a generalization gap.

### Heart Disease

Cleveland OOF predictions were used for threshold selection. Hungarian is the primary external Test. Switzerland and VA offer additional site comparisons. Changes in prevalence and feature missingness across sites can change accuracy and positive predictive value.

### Leakage checks

Public tabular replays remove duplicate and conflicting feature profiles before splitting. Clinical patient IDs and collection timing are unavailable. CKD diagnostic inputs and missingness may encode clinical workup. Image hash screening cannot establish independent patients.

### Class imbalance

Accuracy weights each row equally. A majority-class classifier can score well while missing most positive cases. Check positive recall, precision, and the confusion matrix alongside macro F1.

### Synthetic labels

The active Sepsis and Stroke demo generators shuffle labels after generation. Scores describe seeded synthetic rows and cannot estimate performance on patients.

### Phase 25 cohorts

The Sepsis task classifies current hourly status. Hours from a single ICU stay are correlated. Stroke uses self-reported prior status in NHANES adults and has no incident outcomes or follow-up.

### Phase 25 validation

Validation informed candidate and threshold choice. The disjoint Test cohorts provide the appropriate fixed-model comparison. The data are retrospective and cohort-specific.

### Confusion matrix

Rows are actual 0 and 1. Columns are predicted 0 and 1. AUC uses positive probabilities.

### CKD Test (3.0)

100 rows with 62 positives. Accuracy 99.0%, positive recall 98.4%, precision 100.0%, and 1 missed positive.

### Diabetes Test (3.0)

192 rows with 67 positives. Accuracy 71.9%, positive recall 77.6%, precision 57.1%, and 15 missed positives.

### Heart Disease Test (3.0)

293 rows with 105 positives. Accuracy 80.2%, positive recall 76.2%, precision 70.8%, and 25 missed positives.

### Liver Disease Test (3.0)

143 rows with 102 positives. Accuracy 67.1%, positive recall 57.8%, precision 93.7%, and 43 missed positives.

### Pneumonia Test (3.0)

624 rows with 390 positives. Accuracy 87.3%, positive recall 97.4%, precision 84.6%, and 10 missed positives.

### Sepsis Test (1.0)

100 rows with 35 positives. Accuracy 65.0%, positive recall 0.0%, precision 0.0%, and 35 missed positives.

### Stroke Test (1.0)

100 rows with 88 positives. Accuracy 88.0%, positive recall 100.0%, precision 88.0%, and 0 missed positives.

### Sepsis Test (sepsis_research_v1)

12,615 rows with 140 positives. Accuracy 84.8%, positive recall 36.4%, precision 2.7%, and 89 missed positives.

### Stroke Test (stroke_status_research_v1)

785 rows with 25 positives. Accuracy 84.8%, positive recall 36.0%, precision 8.0%, and 16 missed positives.

### Synthetic operating points

The Sepsis demo predicted every Test row negative. The Stroke demo predicted every Test row positive, yielding 88% accuracy on an 88% positive split and 0% specificity.

### Pneumonia Validation to Test (3.0)

Macro F1 moved from 92.7% to 85.6% (-7.1 percentage points). Positive recall moved from 94.0% to 97.4%.

### Sepsis Validation to Test (sepsis_research_v1)

Macro F1 moved from 47.7% to 48.4% (+0.7 percentage points). Positive recall moved from 25.4% to 36.4%.

### Stroke Validation to Test (stroke_status_research_v1)

Macro F1 moved from 55.1% to 52.4% (-2.7 percentage points). Positive recall moved from 37.2% to 36.0%.

### Sepsis Validation replay discrepancy

ROC-AUC: fresh 0.61207708, saved 0.61207507. The confusion matrix matches. The original validation score vector was not saved. Numerical differences among near-tied scores could explain the AUC difference, but the original score ordering cannot be verified.

## Validation availability and source checks

- **CKD Validation** — N/A — Not Reproducible. Original release used training-only CV and a 25% Test holdout.
- **CKD Test** — Fresh artifact replay. Matches available saved metrics and counts.
- **CKD Cross-Validation** — New training-only 5-fold OOF, fixed threshold 0.5. New evaluation.
- **Diabetes Validation** — N/A — Not Reproducible. Original release used training-only CV and a 25% Test holdout.
- **Diabetes Test** — Fresh artifact replay. Matches available saved metrics and counts.
- **Diabetes Cross-Validation** — New training-only 5-fold OOF, fixed threshold 0.5. New evaluation.
- **Heart Disease Validation** — N/A — Not Reproducible. Cleveland used for fitting and threshold selection via CV.
- **Heart Disease Test** — Fresh external site replay. Matches available saved metrics and counts.
- **Heart Disease External Test (switzerland)** — Fresh external site replay. Matches available saved metrics and counts.
- **Heart Disease External Test (va)** — Fresh external site replay. Matches available saved metrics and counts.
- **Liver Disease Validation** — N/A — Not Reproducible. Original release used training-only CV and a 25% Test holdout.
- **Liver Disease Test** — Fresh artifact replay. Matches available saved metrics and counts.
- **Liver Disease Cross-Validation** — New training-only 5-fold OOF, fixed threshold 0.5. New evaluation.
- **Pneumonia Validation** — Fresh official Validation partition, first scored here. New evaluation.
- **Pneumonia Test** — Fresh official Test replay. Matches available saved metrics and counts.
- **Sepsis Validation** — N/A — Not Reproducible. No independent original Validation set. The estimator's early-stopping subset shares preprocessing fitted on its parent Training partition.
- **Sepsis Test** — Fresh artifact replay. Matches available saved metrics and counts.
- **Stroke Validation** — N/A — Not Reproducible. No independent original Validation set. The estimator's early-stopping subset shares preprocessing fitted on its parent Training partition.
- **Stroke Test** — Fresh artifact replay. Matches available saved metrics and counts.

## Reproduction

`.venv/Scripts/python.exe test_all_models_table.py --phase19 "D:\MedTwinAI-phase19\data" --phase25 "D:\MedTwinAI-phase25" --public-inputs "C:\Users\abinr\AppData\Local\Temp\medtwin-eval-sources"`

The workbook logs input and model hashes, cohort checks and source paths. The small Pima and UCI Heart source files are fetched on cache misses and checked against their release hashes. Phase 19 inputs are ckd.csv, ilpd.csv and pneumoniamnist.npz.

The prediction CSV records hard labels, positive probabilities, and cohort row positions.
