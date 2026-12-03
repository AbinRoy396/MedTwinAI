# AI model evaluation, calibration and reliability, Phase 5B

Phase 5B adds an offline aggregate evaluator and an inventory of existing benchmark evidence. All seven release
artifacts executed on complete synthetic fixtures. The checkout contains no disease evaluation rows, row-level
predictions, subject keys or approved independent evaluation dataset. No datasets were downloaded. No new disease
discrimination, calibration or clinical performance estimates were measured. The historical figures below are
identified separately from the tests conducted in this phase.

## Model and dataset inventory

The exact artifact filenames, model versions, input types and order, preprocessing, output semantics and existing
operating thresholds are in the [Phase 5A release inventory](disease-risk-integration-phase-5a.md). The
[registry](../ai/models/registry.json) records provenance and evidence status. The
[release manifest](../ai/models/release_manifest.json) approves artifact bytes. The offline inventory records both
the artifact hash and the source summary hash without implying that the historical summary proves the training chain.

| Model | Target and artifact type | Historical evaluation and principal limits |
| --- | --- | --- |
| Heart disease 3.0 | UCI angiographic label num > 0, logistic pipeline | Cleveland OOF and three historical site holdouts. Cleveland OOF uses fold-specific fits. Hungary excluded one exact Cleveland input match. Switzerland lacked cholesterol for 123/123 and fasting sugar for 75/123. VA lacked resting BP for 57/200 and cholesterol for 56/200. Person overlap and pre-assessment acquisition remain unverified. |
| Diabetes 3.0 | OpenML 37 tested_positive, logistic pipeline | Pima cohort, 576 train and 192 holdout, 0 exact duplicates reported. Physiological zeros were treated as missing for designated fields. Adult Pima women in this historical cohort do not establish applicability to other groups. |
| CKD 3.0 | UCI class=ckd, logistic pipeline | 300 train and 100 holdout, 0 exact duplicates reported. Missingness-only AUROC 0.823 is an earlier exploratory result on an examined split. Diagnostic assays and comorbidities can encode diagnosis or workup timing. Index time, patient overlap and population transportability remain unresolved. |
| Liver disease 3.0 | ILPD Selector=1, logistic pipeline | Regional benchmark, 427 train and 143 holdout after 13 duplicate rows excluded. 43/102 positives were missed at the stored threshold. Prior threshold comparisons reused the examined split and establish no alternative operating point. |
| Pneumonia 3.0 | PneumoniaMNIST label 1, pixel logistic regression | Official train 4,708, test 624. No exact train-image matches were reported. Subject and near-duplicate overlap, image acquisition shift and pediatric population applicability are unverified. |
| Stroke risk 1.0 | Heuristic surrogate label, histogram gradient boosting | Synthetic demonstration. Generated labels can reflect the simulated rules. There is no independent clinical target, cohort, calibration or demographic evidence. |
| Sepsis 1.0 | Heuristic surrogate label, histogram gradient boosting | Synthetic demonstration. No real ICU evaluation, onset-time ground truth, intended-use calibration or demographic evidence. |

Sources for the public evaluations include the [training scripts](../ai/train_public_diseases.py),
[heart script](../ai/train_heart_benchmark.py), [public summaries](../ai/models/public_disease_metrics.json),
[heart summaries](../ai/models/heart_disease_benchmark_metrics.json), and
[previous operating-point audit](evaluation_reports/public_operating_point_audit.md). Some dataset cards describe
older models, including the CKD card's synthetic description. The release inventory above uses the versioned training
scripts and registry for the active artifacts. UCI lists CC BY 4.0 terms for Heart Disease, CKD and ILPD.
MedMNIST lists CC BY 4.0 for the PneumoniaMNIST source. CC BY 4.0 permits sharing and adaptation with appropriate
attribution under its terms. OpenML identifies dataset 37 as public and requests citation, but the inspected listing
did not establish an explicit reuse license. Confirm the license for the exact release, any institutional requirements
and permitted use before importing evaluation rows. [UCI Heart Disease](https://archive.ics.uci.edu/dataset/45/heart+disease)
· [UCI CKD](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease)
· [UCI ILPD](https://archive.ics.uci.edu/dataset/225/ilpd)
· [MedMNIST licenses](https://medmnist.com/v1)
· [OpenML dataset 37](https://www.openml.org/search?type=data&id=37)

Raw missingness and duplicate counts, sample identity, timestamp alignment and subgroup reliability cannot be
independently verified from aggregates.

## Measured evidence and calibration

These are stored historical confusion counts and metrics. Sensitivity and specificity are derived from stored counts.
Confusion order is TN, FP, FN, TP. All eight results are historical research benchmarks. The three heart site holdouts
offer cross-site evidence from the same UCI collection, with no prospective or independent intended-use evaluation.

| Benchmark | n | Positives | TN / FP / FN / TP | Sensitivity | Specificity | AUROC | Brier |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| Heart Cleveland OOF | 303 | 139 | 130 / 34 / 29 / 110 | .791 | .793 | .841 | .160 |
| Heart Hungary | 293 | 105 | 155 / 33 / 25 / 80 | .762 | .824 | .835 | .153 |
| Heart Switzerland | 123 | 115 | 4 / 4 / 20 / 95 | .826 | .500 | .764 | .157 |
| Heart VA | 200 | 149 | 21 / 30 / 24 / 125 | .839 | .412 | .684 | .186 |
| Diabetes | 192 | 67 | 86 / 39 / 15 / 52 | .776 | .688 | .824 | .170 |
| CKD | 100 | 62 | 38 / 0 / 1 / 61 | .984 | 1.000 | 1.000 | .009 |
| Liver disease | 143 | 102 | 37 / 4 / 43 / 59 | .578 | .902 | .752 | .173 |
| Pneumonia | 624 | 390 | 165 / 69 / 10 / 380 | .974 | .705 | .924 | .123 |

The [historical reliability diagram](evaluation_reports/phase-5b-historical-reliability.png) plots published bins.
Point size increases with the bin count. These summaries cannot recover a precision-recall curve, individual scores,
calibration slope/intercept, new confidence intervals or subgroup estimates. High historical discrimination and low
Brier loss in CKD do not resolve leakage. Liver false negatives and Swiss/VA specificity illustrate limits on
transportability at the existing operating point. No synthetic calibration or clinical performance is reported.

## Reproduce the inventory and offline evaluation

From the repository root using the repository's Python 3.12 test environment:

```powershell
py -3.12 -m backend.app.evaluate_release --historical
py -3.12 -m backend.app.evaluate_release --historical --reliability-png historical-local.png
py -3.12 -m backend.app.evaluate_release --dataset approved-local.json --approval reviewed-approval.json
py -3.12 -m pytest backend/tests/test_model_evaluation.py -q
```

The reviewed approval JSON holds dataset ID, exact dataset SHA-256, model ID and version, artifact SHA-256, evidence
category and approval reference. It can include training feature hashes and a separate calibration approval.
See `DatasetApproval` in the [evaluator](../backend/app/model_evaluation.py). Approval is supplied by a trusted offline
operator after governance review. A hash identifies content. It does not establish provenance, independence or
permitted use. Keep the manifest and model directory immutable during a run.

The dataset JSON has an ordered `feature_order` array, an exact `units` map (see `MODEL_UNITS`), and a `rows` array
with ordered feature arrays and binary labels. Units apply to the documented subset in the map. Remaining acquisition
definitions must be reviewed before approval. Units are never inferred or converted. A dataset with missing fields,
unexpected categories, invalid values, incompatible units, a wrong input order, or known diabetes imputation sentinels
is rejected as a whole. Rows are never silently dropped. Repeated feature vectors with the same labels remain in the
denominator and are counted. Conflicting labels block evaluation. Known exact training-feature matches block a labeled
benchmark evaluation. A null overlap count means training fingerprints were absent. Exact feature matches cannot
establish person overlap, temporal leakage or near-duplicate image overlap.

The runner uses the existing inference preprocessing and estimator class policy or stored threshold. Reports contain
aggregate counts, denominators, prevalence, sensitivity, specificity, PPV, NPV, F1, ROC-AUC and AUPRC measured as
average precision when defined. Undefined metrics are null. Calibration requires an explicitly approved labeled
benchmark, both classes, nonempty training fingerprints without exact overlap and no duplicate feature vectors.
Eligible runs return descriptive Brier and ten fixed-width reliability bins. A PNG can be generated with
`--reliability-png`. Plots use aggregate values and never overwrite an existing file. Synthetic reports contain
fixture counts without quality metrics. There is no random split, bootstrap, fitting, recalibration, chart connection
or prediction persistence in the evaluator.

## Heart contract discrepancy

The active benchmark script intentionally fits `age, sex, cp, trestbps, chol, fbs, restecg` in that order.
The public schema describes a 13-feature Cleveland feature set, including
`thal, oldpeak, thalach, slope, ca, exang` in addition to the seven fitted features. The benchmark intentionally omits
angiographic vessel count because it is measured with the outcome. The seven-column imputation, scaling and encoding
pipeline accepts its own versioned input contract. Retrospective artifact evaluation takes exactly seven inputs and
never projects a 13-input payload by silently dropping fields. Phase 5A clinical readiness remains blocked.
A versioned endpoint contract aligned to the seven-feature benchmark, or a separately approved and evaluated future
artifact with a different feature contract, requires clinical, scientific, backend and frontend approval.

## Phase 6A

Obtain approval for immutable train/evaluation manifests, source licenses and assessment-time feature definitions.
Specify target populations and index dates before evaluation, verify subject and site independence and investigate
pneumonia near-duplicates. Assess calibration and uncertainty on an untouched compatible cohort and report subgroup
sample sizes and missingness before estimating demographic performance. Verify the intended runtime and optional
Torch stack separately. Keep clinical publication and prediction gates disabled pending independent review.

## Verification results

| Suite | Passed | Failed | Skipped | Warnings | Collection errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| Backend and Digital Twin, including disposable loopback PostgreSQL 16.13 | 351 | 0 | 8 | 35 | 0 |
| Authenticated PostgreSQL workspace, separate fresh synthetic database | 3 | 0 | 0 | 23 | 0 |
| Phase 5A readiness plus Phase 5B evaluation, included in the full run | 52 | 0 | 0 | 17 | 0 |
| Optional standalone AI imaging | 0 | 0 | 0 | 0 | 1 |

Phase 5B added 26 test cases. They cover release execution and unchanged hashes, deterministic results, known metric
arithmetic, eligibility and plot generation, invalid or corrupted inputs, duplicates, exact overlap, unavailable
dependencies and sanitized preprocessing failures. The standalone CLI also completed a two-row synthetic smoke
test and reproduced the historical PNG byte for byte. Its output contained no per-row scores.

Three full-suite skips passed in the separate workspace run. Four non-root Linux deployment cases remained skipped
in this Windows environment. Torch was unavailable, so the optional artifact test skipped and the standalone imaging
suite failed collection. Torch-dependent ECG, X-ray and multimodal tests remain unverified. The scikit-learn
pneumonia release did execute.
