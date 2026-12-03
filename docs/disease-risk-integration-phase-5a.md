# Evidence-aware disease-risk integration, Phase 5A

Phase 5A adds an internal read-only assessment over committed clinical evidence. The supported read path is
`PostgresClinicalHistoryProjection.load_disease_risk_readiness`. It uses the existing clinician session, current
assignment, patient lock, receipt verification and publication watermark. The pure assessor accepts a trusted
`LongitudinalState` from that boundary. A supplied Phase 3B trend summary must belong to the same patient and snapshot.
Trend statistics are never used as model features. No routes, database migrations, production gates or clinical writers
were added.

## Release inventory

These are the seven production-module artifact contracts inspected from manifest-approved releases, rather than the
separate legacy demo estimators exercised by some repository tests. All paths are relative to `ai/models`. The
[feature schemas](../ai/diseases/feature_schemas.py) specify required value types, ranges, categorical encodings and
documented units. The following order is the existing fitted order, with the image represented as one schema field.
Values are numeric scalars (bounded integer/categorical codes or bounded floats in the schema), except pneumonia.
The [registry](../ai/models/registry.json) links to the existing model cards, dataset cards and evaluation reports.

| Model | Version and artifact | Ordered inputs | Existing classifier rule |
| --- | --- | --- | --- |
| Heart disease | 3.0, heart_disease_benchmark.joblib | age, sex, cp, trestbps, chol, fbs, restecg | Positive at 0.4749999999999999 |
| Diabetes | 3.0, diabetes_public.joblib | pregnancies, glucose, blood_pressure, skin_thickness, insulin, bmi, diabetes_pedigree, age | Positive at 0.29 |
| CKD | 3.0, ckd_public.joblib | age, bp, sg, al, su, rbc, pc, pcc, ba, bgr, bu, sc, sod, pot, hemo, pcv, wc, rc, htn, dm, cad, appet, pe, ane | Positive at 0.4699999999999999 |
| Liver disease | 3.0, liver_disease_public.joblib | age, gender, total_bilirubin, direct_bilirubin, alkaline_phosphotase, sgpt, sgot, total_proteins, albumin, ag_ratio | Positive at 0.7449999999999999 |
| Pneumonia | 3.0, pneumonia_public.joblib | pixels, 784 row-major 8-bit grayscale values | Positive at 0.73 |
| Stroke risk | 1.0, stroke_model.joblib | age, bmi, systolic_bp, smoking, diabetes, heart_disease, exercise, family_history, atrial_fib, cholesterol | Estimator class prediction, no separate threshold stored |
| Sepsis | 1.0, sepsis_model.joblib | age, temperature, heart_rate, respiratory_rate, wbc_count, oxygen_saturation, map, lactate, sepsis_history, immunocompromised | Estimator class prediction, no separate threshold stored |

- All seven use joblib and scikit-learn 1.7.2 in the qualified test runtime, with NumPy, pandas and the existing
  scikit-learn dependencies. The tabular benchmark logistic pipelines use named pandas columns, median imputation
  plus scaling for numeric branches, and most-frequent imputation plus one-hot encoding for categorical branches
  where present. Diabetes preprocessing also converts zeros to missing for glucose, blood pressure, skin thickness,
  insulin and BMI. The synthetic verifier rejects valid-in-schema insulin and skin thickness zeros that would
  otherwise trigger that behavior. All required values must be supplied explicitly.
- Pneumonia uses scikit-learn logistic regression with pixels divided by 255 by the existing predictor. There is
  no missing-pixel fill. This is distinct from the optional Torch imaging stack.
- Stroke and sepsis use the serialized imputer and scaler when present, followed by histogram gradient boosting.
  Their labels and classifier confidence describe synthetic demonstrations. Neither is eligible for clinical readiness.
- Public models use benchmark class labels and confidence derived from the selected class score. Stroke and sepsis
  use the predicted class and maximal class score. The compatibility verifier returns only the execution disposition.
  No existing threshold was changed, and execution does not establish calibration, diagnostic accuracy, a future
  probability, or clinical applicability.

## Evidence decisions

| Model | Evidence decision and material limitations |
| --- | --- |
| Heart disease | Contract unresolved. The public schema requires 13 fields while the artifact expects 7 in a different order. Resting BP is in mmHg, cholesterol is serum mg/dL, fasting blood sugar is a coded flag, and resting ECG is categorical. Verified acquisition protocols, coding and cross-site population applicability remain unresolved. |
| Diabetes | The only candidate mapping is glucose in mg/dL with documented two-hour OGTT plasma context. Diastolic BP (mmHg), triceps skinfold (mm), two-hour serum insulin (micro-units/mL), BMI (kg/m²), pregnancies, age and the pedigree function have no approved committed mappings. Pima cohort applicability and the measurement protocol still require review. |
| CKD | Candidate mappings cover sodium and potassium in mEq/L, hemoglobin in g/dL under the existing pilot convention, random glucose in mg/dL and serum creatinine in mg/dL. The benchmark hemoglobin unit label and the assay/specimen and index-time definitions remain unresolved. Routine history cannot establish the model's urine findings or categorical inputs. Missingness and measurements near diagnosis can bias the benchmark. |
| Liver disease | Serum/blood analyte definitions, assay methods and feature timing are unresolved. The chart has ALT/AST in U/L, while the feature contract lists SGPT/SGOT in IU/L. This adapter does not assume equivalence or calculate a ratio. False negatives and transportability remain limitations. |
| Pneumonia | No verified pediatric chest X-ray input, clinical image preprocessing or study linking is supplied by the current document pathway. The 28×28 benchmark cannot establish deployment performance or resolve patient overlap. |
| Stroke and sepsis | Synthetic only. No clinical mapping or applicability. Synthetic status is independent of technical fixture execution. |

Mapped features preserve the original observation with event and receipt IDs, reviewer and review IDs, document and
candidate IDs, extraction run, parser version, source anchors, original/corrected values and correction lineage.
An `available` feature is a partial candidate passing the implemented checks. It is not an approval of the unresolved
benchmark measurement protocol. The assessor requires an exact unit, clinical instant and documented specimen, timing
and method, with exact matches where the contract names a specimen or timing. No free-form label establishes a missing
benchmark method specification. The current PDF publication contract does not emit verified specimen, collection timing
or method. Legacy demographics, health history, vitals and risk scores do not supply verified model features by default.
No conversion, imputation, numeric string coercion, rounding of fractional integer features, or fallback to an old value
after a more recent conflict occurs.

The source state excludes superseded observations and withholds ambiguous, conflicting and same-time duplicated
measurements. Exact identity replays coalesce upstream. Backdated records affect the snapshot identity and preserve
clinical chronology rather than replacing a newer validated reading. Readiness distinguishes missing mapped inputs,
incompatible evidence, unsupported mappings, unresolved contracts and unavailable artifacts. No current clinical
contract reaches READY. The earlier Phase 3 feature-preparation helper remains a compatibility interface for descriptive
partial features and is not an inference gate.

## Isolation and compatibility

The clinical read checks registry release identity and manifest-approved bytes without deserializing them. Missing,
unapproved or corrupt artifacts are reported explicitly. The optional offline verification path accepts ordered synthetic
fixtures only by operational contract and has no patient snapshot interface or persistence dependency. It checks
strict types and ranges, artifact integrity, scikit-learn release compatibility, stored feature order and dimensions,
class order, threshold and output shape. It uses the existing release loaders, which verify bytes again before
deserialization. Keep the release manifest and artifact directory immutable for the entire verification run. A hash
establishes identity against that trusted manifest. It does not make arbitrary joblib pickle content safe.
No model download or replacement occurs. Unexpected failures return stable dispositions without raw exception content.

## Phase 5B handoff

1. Obtain database and clinical-owner approval for documented specimen, verified collection time and assay/method
   vocabularies, clinical feature coding, source authority and correction handling. Preserve unknowns and provenance.
2. Reconcile the heart public schema with the exact release contract through a separately reviewed compatibility plan.
3. Define index time, acquisition windows and patient eligibility per model. Audit CKD feature availability relative to
   diagnosis and audit calibration, transportability and subgroup evidence on approved independent sets.
4. Define a separate authorized, verified image workflow and address patient-level overlap before considering pneumonia.
5. Reverify artifacts under the intended runtime, confirm role grants and immutable mount behavior and keep all
   automatic inference and write gates disabled pending independent review.

## Verification

Run the suites from the repository root using Python 3.12. Set `MEDTWIN_DOCUMENT_TEST_DATABASE_URL` to a disposable
loopback PostgreSQL 16 DSN to include committed publication and authorized readiness. Run the workspace suite in a separate
process with the same disposable database migrated, `MEDTWIN_AUTH=1`, `MEDTWIN_STORAGE=postgres` and `DATABASE_URL` set.

```powershell
py -3.12 -m pytest backend/tests digital_twin/tests -q -rs
py -3.12 -m pytest backend/tests/test_disease_risk_readiness.py -q
py -3.12 -m pytest backend/tests/test_workspace.py -q
```

The isolated compatibility cases execute the actual seven release estimators using complete synthetic vectors. The
PostgreSQL case verifies a committed receipt, current clinician patient scope, researcher denial, cross-patient denial,
no inference dispatch and unchanged prediction and Twin state. The detailed test assertions are in
[test_disease_risk_readiness.py](../backend/tests/test_disease_risk_readiness.py) and
[test_longitudinal_state_postgres.py](../backend/tests/test_longitudinal_state_postgres.py).

| Suite | Passed | Failed | Skipped | Warnings | Collection errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| Backend and Digital Twin with loopback PostgreSQL 16.13 | 325 | 0 | 8 | 35 | 0 |
| Separate authenticated PostgreSQL workspace | 3 | 0 | 0 | 23 | 0 |
| Focused Phase 5A readiness and inference | 26 | 0 | 0 | 3 | 0 |
| Standalone AI imaging, collection attempt | 0 | 0 | 0 | 0 | 1 |

The focused suite is included in the full run. Of the eight full-suite skips, three workspace cases passed separately.
Four opt-in non-root Linux deployment cases were not rerun in this Windows verification. One optional Torch
artifact case skipped. The standalone imaging module could not collect because Torch was unavailable, so its ECG,
chest X-ray and multimodal checks remain unverified. The scikit-learn PneumoniaMNIST artifact did execute.
