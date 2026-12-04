# Phase 10 model evaluation matrix

## Seven registered disease artifacts

The release inventory below refers to the artifact actually loaded by the app, not older alternate model cards or
standalone experiments. The five benchmark artifacts are scikit-learn logistic classifiers with joblib packaging.
Stroke and sepsis use scikit-learn histogram gradient boosting and serialized preprocessing from synthetic cohorts.
All seven passed manifest integrity checks and executed on complete synthetic fixtures in the backend regression.
Synthetic execution verifies software compatibility only. Every model remains blocked for verified clinical inference.

| Category | Artifact and version | Data and release feature contract | Verified behavior and remaining action |
| --- | --- | --- | --- |
| CKD | ckd_public.joblib 3.0 | [UCI CKD](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease), 400 total, 100 held out, 62 positive. 24 ordered fields include age, BP, urine specific gravity and coded urinalysis, random blood glucose, urea, serum creatinine, sodium/potassium, hemoglobin and blood counts, comorbidities, appetite and edema. | Benchmark works, clinical use blocked. Audit diagnosis-adjacent collection times, missingness signals and local hemoglobin unit ambiguity. Obtain a patient-separated pre-index cohort. |
| Diabetes | diabetes_public.joblib 3.0 | [OpenML 37](https://www.openml.org/search?type=data&id=37&sort=nr_of_likes&status=active), 768 total, 192 held out, 67 positive. Pregnancies, two-hour OGTT plasma glucose mg/dL, diastolic BP mmHg, skinfold mm, two-hour serum insulin, BMI, pedigree, age. | Benchmark works, clinical use blocked. Resolve rights, cohort applicability, precise OGTT and serum context, and zero-as-missing semantics. |
| Heart disease | heart_disease_benchmark.joblib 3.0 | [UCI Heart Disease](https://archive.ics.uci.edu/dataset/45/heart+disease). Cleveland 303, 139 positive; three separate site cohorts. Fitted order is age, sex, cp, trestbps in mmHg, chol in mg/dL, fbs coded, restecg coded. | Artifact works. Public HeartDiseaseInput requires 13; handler projects the request onto seven fitted fields. Clinical readiness blocks the mismatch. Publish a separately approved, versioned explicit contract, preserve legacy API compatibility and test site transfer. |
| Liver disease | liver_disease_public.joblib 3.0 | [UCI ILPD](https://archive.ics.uci.edu/dataset/225/ilpd), 583 original records, 570 after 13 duplicates, 143 held out, 102 positive. Age, gender, total/direct bilirubin mg/dL, alkaline phosphatase, ALT/AST IU/L, total protein and albumin g/dL, A/G ratio. | Benchmark works, clinical use blocked. Review 43 false negatives and assay/population differences. Validate independently before reconsidering threshold. |
| Lung / pneumonia | pneumonia_public.joblib 3.0 | [PneumoniaMNIST](https://medmnist.com/v1), 4,708 training, 624 test, 390 test positives. A row-major vector of exactly 784 grayscale uint8 pixels, normalized by 255. | Benchmark works on that exact image contract. No adult, CT, general lung disease or radiology workflow claim. Investigate patient overlap and near duplicates and obtain independently labeled CXRs. |
| Stroke | stroke_model.joblib 1.0 | Synthetic surrogate. Age, BMI, systolic BP, smoking, diabetes, heart disease, exercise, family history, AF and cholesterol. Exact cohort count/linkage for the release was not established. | Actual estimator execution on synthetic inputs, with a deliberately nonclinical response. A future trained model needs adjudicated outcomes, follow-up and an approved longitudinal cohort. |
| Sepsis | sepsis_model.joblib 1.0 | Synthetic surrogate. Age, temperature, heart and respiratory rate, WBC, saturation, MAP, lactate, sepsis history and immunocompromise. Exact cohort count/linkage for the release was not established. | Actual estimator execution on synthetic inputs, with a deliberately nonclinical response. A future model requires a time-stamped onset definition and patient-level ICU evaluation. |

The tabular public pipelines use training-fitted median and most-frequent imputation plus scaling and one-hot encoding
as applicable. Diabetes transforms designated physiologically invalid zeros into missing values. Pneumonia requires
all pixels. Stroke and sepsis use the existing fitted imputer/scaler where present. The precise coded categories,
ranges, units and order are documented in [feature_schemas.py](../ai/diseases/feature_schemas.py) and the
[Phase 5A artifact inventory](disease-risk-integration-phase-5a.md). The public training entry points are
[train_heart_benchmark.py](../ai/train_heart_benchmark.py) and [train_public_diseases.py](../ai/train_public_diseases.py).
The synthetic generation/training project is [train_all_diseases.py](../ai/train_all_diseases.py).
Several old disease-specific classes and dataset/model cards describe earlier releases. Use the
[active registry](../ai/models/registry.json) and [release manifest](../ai/models/release_manifest.json) for identity.

Stored operating scores are CKD 0.470, diabetes 0.290, heart 0.475, liver 0.745 and pneumonia 0.730, rounded here
for display. Stroke/sepsis use estimator class decisions. No threshold or preprocessing changed.

## Historical measured results

Values below are stored aggregates or arithmetic on stored confusion counts. Order is TN, FP, FN, TP. Acc, precision,
sensitivity, specificity, F1, AUROC and Brier are reported as proportions. The verification run produced no new
benchmark estimate. [Stored public metrics](../ai/models/public_disease_metrics.json) and
[heart site metrics](../ai/models/heart_disease_benchmark_metrics.json).

| Cohort | n / positive | Confusion | Acc | Precision | Sens | Spec | F1 | AUROC | Brier |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CKD | 100 / 62 | 38 / 0 / 1 / 61 | .990 | 1.000 | .984 | 1.000 | .992 | 1.000 | .009 |
| Diabetes | 192 / 67 | 86 / 39 / 15 / 52 | .719 | .571 | .776 | .688 | .658 | .824 | .170 |
| Heart Cleveland OOF | 303 / 139 | 130 / 34 / 29 / 110 | .792 | .764 | .791 | .793 | .777 | .841 | .160 |
| Heart Hungary | 293 / 105 | 155 / 33 / 25 / 80 | .802 | .708 | .762 | .824 | .734 | .835 | .153 |
| Heart Switzerland | 123 / 115 | 4 / 4 / 20 / 95 | .805 | .960 | .826 | .500 | .888 | .764 | .157 |
| Heart VA | 200 / 149 | 21 / 30 / 24 / 125 | .730 | .806 | .839 | .412 | .822 | .684 | .186 |
| Liver | 143 / 102 | 37 / 4 / 43 / 59 | .671 | .937 | .578 | .902 | .715 | .752 | .173 |
| Pneumonia | 624 / 390 | 165 / 69 / 10 / 380 | .873 | .846 | .974 | .705 | .906 | .924 | .123 |
| Stroke | unavailable | unavailable | — | — | — | — | — | — | — |
| Sepsis | unavailable | unavailable | — | — | — | — | — | — | — |

AUPRC, new confidence intervals, calibration slope/intercept and demographic subgroup performance cannot be
reconstructed from the available aggregates. Historical Brier and [reliability bins](model-evaluation-phase-5b.md)
are descriptive. Cleveland OOF uses fold-specific fits. The other heart sites reveal transfer variation and
extreme class imbalance at the Swiss site. CKD's high internal score is especially vulnerable to temporal leakage.
Modern independent clinical validation is unavailable for every model.

90% test accuracy is aspirational. Do not select a model or threshold from final-test results. Split by patient,
then assess source/site/time separation and outcome availability at index time. Track duplicates, imbalance and
missingness. Compare AUROC, average precision with prevalence baseline, sensitivity, specificity, false negatives,
Brier, reliability and uncertainty before interpreting accuracy. Use cohort-specific intervals and minimum subgroup
support. For segmentation record per-case Dice, IoU, surface distance and small-lesion sensitivity. For ejection
fraction record MAE and agreement, with independent clinical sign-off before any use.

## Phase 19 update

Four new offline tabular fits and two compact imaging fits executed. The original model registry, approved artifacts, required fields and thresholds were preserved. The new PTB-XL and CXR checkpoints are CPU-only research artifacts; they are not registered or clinically enabled. See [Phase 19 seven-model results](PHASE19_SEVEN_MODEL_EVALUATION.md), [imaging results](PHASE19_FOUR_ORGAN_IMAGING.md), and the [final report](PHASE19_FINAL_REPORT.md).

| Category | Phase 19 new evidence | Current status |
| --- | --- | --- |
| CKD | Age/BP and missingness-only CPU fits; missingness-only AUROC .836 | Offline only; small restricted cohort, no patient IDs or timing; historical .990 accuracy is not promoted. |
| Diabetes | No new fit | Rights for exact OpenML dataset remain unresolved. |
| Heart | PTB-XL compact ECG binary classifier, test AUROC .781 | Offline; not a general heart-disease model. Existing seven-feature/fourteen-field contract mismatch remains explicitly isolated. |
| Liver | ILPD logistic and forest fits; test sensitivities .755 and .814 | Offline; patient IDs unavailable; historical artifact missed 43/102 positive cases. |
| Lung | Pediatric CXR compact classifier, filtered test AUROC .914 | Offline; no patient identifiers; hash filtering does not establish patient independence or adult applicability. |
| Sepsis | No new fit; synthetic estimator retained | Requires approved time-indexed outcome cohort and leakage-safe temporal evaluation. |
| Stroke | No new fit; synthetic estimator retained | Requires controlled longitudinal incident-outcome cohort; cross-sectional labels cannot establish future risk. |

All results are retrospective research estimates and not clinical validation. No new endpoint, registry release, or clinical production inference was added.

## Phase 21 update

Phase 21 added an explicitly separate UCI Early Stage Diabetes symptom-survey task. With exact feature vectors grouped across a fixed train/validation/test split, CPU logistic regression achieved held-out accuracy .819, AUROC .913 and AUPRC .956; a random forest achieved .924, .963 and .983. This is not a reproduction of Pima diabetes and does not establish prospective or lab-confirmed prediction.

The compact PTB-XL ECG and pediatric PneumoniaMNIST experiments were repeated on the RTX 4050 using CUDA-enabled PyTorch. The ECG test result was .688 accuracy / .783 AUROC / .784 AUPRC on 48 records. The CXR test result was .835 / .914 / .903 on 449 hash-filtered pediatric images. Repeated seeded GPU fits differed; GPU determinism was not established. CKD and liver Phase 19 results were not retrained in Phase 21. Sepsis, stroke, kidney segmentation and liver segmentation remain without evaluated real-cohort models.

All Phase 21 artifacts remain offline and are not release-manifest entries. Full limitations, splits and hashes are in the [Phase 21 seven-category report](PHASE21_SEVEN_MODEL_EVALUATION.md) and [final report](PHASE21_FINAL_REPORT.md).

## Phase 22 update

Phase 22 ran CPU candidate comparisons for CKD, liver disease and UCI dataset 529 diabetes, and repeated the patient-grouped ECG and pediatric CXR CUDA experiments. The selected held-out results were CKD .970 accuracy / 1.000 AUROC / 1.000 AUPRC (n=100), diabetes .829 / .958 / .980 (n=105, validation-selected threshold .15), liver .762 / .781 / .898 (n=143), ECG .708 / .781 / .783 (n=48), and filtered pediatric CXR .835 / .915 / .904 (n=449). All checkpoints load in their offline contracts. The CKD result is especially suspicious because patient separation and feature/outcome timing remain unknown; it is not promoted. Diabetes sensitivity/specificity shifted relative to the Phase 21 threshold-.5 result, so the new result is not described as an accuracy improvement.

No Phase 22 dataset was acquired. No sepsis/stroke cohort model or kidney/liver segmentation model was trained. Existing research artifacts remain outside the registry, all production inference gates remain disabled, and no Phase 22 frontend endpoint or response schema exists. Detailed candidate validation results, confusion matrices, thresholds, checksums and leakage limits are in the [Phase 22 comparison matrix](PHASE22_MODEL_COMPARISON_MATRIX.md), [seven-disease report](PHASE22_SEVEN_DISEASE_TRAINING.md), [leakage assessment](PHASE22_LEAKAGE_AND_VALIDATION.md) and [final report](PHASE22_FINAL_IMPLEMENTATION_REPORT.md).

## Phase 23 artifact replay

Phase 23 made no new fit and did not add checkpoints to the release. All five Phase 22 artifact hashes matched their run logs; their saved holdout metrics were independently replayed, with image-model floating-point differences below 1e-8 absolute tolerance. The Phase 22 values above are confirmed as reproducible predictions from those saved artifacts, not re-reported training or clinical validation. Phase 23 reports the live API status separately: legacy prediction/image routes remain in the application, while Phase 22 artifacts and isolated research routers remain unavailable through the active API. See [Phase 23 model validation](PHASE23_MODEL_VALIDATION.md), [artifact registry audit](PHASE23_ARTIFACT_REGISTRY.md) and [final report](PHASE23_FINAL_REPORT.md).

## Phase 24 integration boundary

Phase 24 added [research_registry.json](../ai/models/research_registry.json) as a separate metadata-only catalogue for the five Phase 22 checkpoints. It records their hashes and replayed held-out metrics, names `MEDTWIN_RESEARCH_ARTIFACT_ROOT` as the external artifact-root configuration, and hard-codes research inference and clinical readiness as disabled. It does not deserialize checkpoints, modify the active release registry or manifest, expose an endpoint, or change any model result. See the [Phase 24 registry report](PHASE24_RESEARCH_ARTIFACT_REGISTRY.md) and [final report](PHASE24_FINAL_IMPLEMENTATION_REPORT.md).

## Phase 25 evaluation

The metadata-only research catalogue now records real-cohort sepsis and cross-sectional stroke-status artifacts. The legacy clinical model registry and synthetic estimators remain unchanged. See [sepsis results](PHASE25_SEPSIS_TRAINING_REPORT.md), [stroke-status results](PHASE25_STROKE_STATUS_TRAINING.md), and [future stroke data blocker](PHASE25_FUTURE_STROKE_RISK.md).

## Phase 26 research verification

All seven registered artifacts replayed synthetic examples. The five Phase 22 test metrics replayed unchanged. The Phase 25 sepsis restriction evaluates inferred pre-onset rows and still shows high false-alert burden. The stroke task is cross-sectional. See [registry](PHASE26_MODEL_REGISTRY.md) and [sepsis evaluation](PHASE26_SEPSIS_PREONSET_EVALUATION.md).

## Phase 28 artifact regression

Phase 28 did not train, tune, evaluate a held-out cohort, change a threshold, or promote an artifact. All seven
existing offline checkpoints loaded and reproduced their frozen synthetic scores within 2e-6 using the existing
Windows Torch-enabled ML environment. Those worker calls used CPU inference; the CUDA-capable interpreter was not
used to claim GPU inference. The initial WSL replay attempt could not import Torch for the ECG/CXR cases; this
dependency limitation and the successful separate-environment replay are documented in
[Phase 28 research regression](PHASE28_RESEARCH_MODEL_REGRESSION.md).

All disease-specific readiness, provenance, test metrics, and limitations in the tables above remain unchanged.
Synthetic score replay is not a new evaluation result and does not alter any model's research-only or blocked status.

## Phase 29 artifact replay

Phase 29 independently verified all seven registry checksums and replayed the fixed synthetic fixtures through the
existing CPU-only research worker. All seven scores matched the frozen Phase 28 fixtures within the established
`2e-6` tolerance. PyTorch reported CUDA available in the Windows environment, but the worker explicitly loads image
checkpoints with `map_location="cpu"` and creates CPU tensors; no GPU inference occurred. No model was trained, tuned,
or reevaluated against a held-out cohort. See the [Phase 29 final report](PHASE29_FINAL_REPORT.md) for hashes and
the exact fixture scores.
