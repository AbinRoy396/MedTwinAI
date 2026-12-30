# MedTwinAI

## V5 research checkpoint

[Windows startup](docs/V5_INSTALLATION.md) · [Engineering status](docs/V5_FINAL_REPORT.md) · [Model evidence](docs/V5_MODEL_RESULTS.md) · [Phase tracker](docs/V5_MASTER_EXECUTION_TRACKER.md)

Synthetic demonstration and controlled research only. No candidate has clinical authorization.

## V4.0 research edition

[Findings](docs/V4_FINAL_REPORT.md) · [90 phases](docs/V4_MASTER_EXECUTION_TRACKER.md) · [28 models](docs/V4_MODEL_RESULTS.md) · [Reproduction](docs/V4_REPRODUCIBILITY.md) · [Synthetic demonstration](docs/V4_DEMONSTRATION_GUIDE.md) · [Paper](paper/v4/main.pdf) · [Defense](docs/v4/defense/defense.pptx)

All original artifacts are preserved. The separate mortality study improved ranking but missed the prediction-set coverage target. No independent PASS or approved replacement. ECG diagnosis, learned medication decisions and deployment remain withheld. [Offline imaging instructions for authorized custodians](docs/V34_VINDR_OFFLINE_GUIDE.md).

## V3.1 model recovery study

[Findings and limits](docs/V31_FINAL_REPORT.md) · [28 original models](docs/V31_MODEL_RESULTS.md) · [Development experiments](docs/V31_CANDIDATE_COMPARISONS.md) · [Temporal replication](docs/V31_INDEPENDENT_VALIDATION.md) · [Manuscript](paper/v31/main.pdf) · [Defense](docs/v31/defense.pptx)

Two frozen models were evaluated on 6,053 later survey respondents. Both classify reported prior stroke. Neither estimates incident risk. All clinical and medication restrictions remain in effect.

## V3 research edition

Explore a fictional longitudinal chart, compare scenarios and inspect the evidence behind 28 original model instances. **Zero models have independent acceptance.** Automated ECG diagnosis and combined medication predictions remain withheld.

[Synthetic demonstration and audit](docs/v3/README.md) · [Model cards](docs/V3_MODEL_CARDS.md) · [Execution tracker](docs/V3_MASTER_EXECUTION_TRACKER.md) · [IEEE manuscript](paper/v3/main.pdf) · [Engineering report](docs/v3/defense/report.pdf) · [Editable presentation](docs/v3/defense/defense.pptx)

### Historical research lab

**v1.5 research lab** · [Guide](docs/V15_USER_GUIDE.md) · [Stroke history](docs/V15_STROKE_EVALUATION.md) · [ICU label transition](docs/V15_SEPSIS_EVALUATION.md) · [Data governance](docs/V15_DATASET_GOVERNANCE.md) · [Reproduction](docs/V15_REPRODUCIBILITY.md) · [Audit](docs/V15_FINAL_AUDIT.md) · [Demo](docs/V15_DEMO_SCRIPT.md)

For supervised fictional scenarios only. The stroke experiment classifies survey history. The ICU experiment missed four of seven positive test cases and produced 237 false alerts. Neither score supports clinical decisions.

**v1.4 medication evidence review** · [Guide](docs/V14_USER_GUIDE.md) · [Architecture](docs/V14_ARCHITECTURE.md) · [Benchmark](docs/V14_MEDICATION_EVALUATION.md) · [Security](docs/V14_SECURITY.md) · [Setup and audit](docs/V14_VERIFICATION.md) · [Demo](docs/V14_DEMO_SCRIPT.md) · [Draft notes](docs/V14_RELEASE_NOTES.md)

The synthetic medication screen missed six of 24 documented interactions on the held-out reference challenge. An unanswered pair or a negative study endpoint cannot establish medication safety. No personalized medication response model is deployed.

**v1.3 experimental ECG** · [Walkthrough](docs/V13_ECG_USER_GUIDE.md) · [Architecture](docs/V13_ECG_ARCHITECTURE.md) · [Offline evaluation](docs/V13_ECG_EVALUATION.md) · [Security](docs/V13_ECG_SECURITY.md) · [Verification](docs/V13_ECG_VERIFICATION.md)

**v1.2 experimental digital twin** · [Clinician guide](docs/V12_USER_GUIDE.md) · [Design](docs/V12_EXPERIMENTAL_TWIN.md) · [Synthetic backtest](docs/V12_EVALUATION.md) · [Setup and verification](docs/V12_VERIFICATION.md)

See the [v1.1 academic release report](docs/V11_VERIFICATION.md) for the ten-product catalog, verified workflows, screenshots and remaining limits. Earlier counts describe historical versions.

**Synthetic medication review demo** — [Installation, evidence register, API, database and walkthrough](docs/RENAL_DEMO.md) · [Phase verification report](docs/SAFETY_VERIFICATION.md).
**Medication Safety v1.0** · [Supported labels, live HTTP demo, verification and limitations](docs/MEDICATION_V1.md). Apply migrations through 014. For an existing synthetic installation, run `python -m app.refresh_safety --synthetic-only` after migration. Direct dose adjustment and condition-based drug suggestions have been retired. This research prototype requires clinician review.

[Academic release 0.2.0-academic.1](docs/releases/0.2.0-academic.1.md) covers installation, the synthetic demonstration, verification, and the release checklist.

An explainable and trustworthy multimodal digital twin prototype for personalized healthcare decision support.

## Project Status
This is an educational decision-support prototype, not a clinically validated system. It contains a Next.js dashboard, FastAPI backend, persistent patient timelines, clinician-review flow, medication-rule checks, and automated verification. Public-data research models and synthetic workflow demos are identified separately in [the Project Bible](PROJECT_BIBLE.md) and [model registry](ai/models/registry.json).

## Reproduce the release demo

The supported clean-checkout route uses Docker Compose, Node.js 22 for the frontend, and Git. From a fresh clone, copy `.env.example` to `.env`, set the same non-production local password in `POSTGRES_PASSWORD` and `DATABASE_URL`, and run:

```bash
docker compose up -d --wait db
docker compose run --rm --build --no-deps backend python -m app.migrate
docker compose up --build --wait
```

Follow [Disease catalog and live demo](#disease-catalog-and-live-demo) to import the sample records, select a patient, run a prediction, record a review, check a proposed medication, and export the timeline. The Compose stack uses PostgreSQL; do not use real patient data.

The CI job in `.github/workflows/ci.yml` builds the Compose stack, runs backend tests and the browser demo, recreates the API container, checks authenticated access against PostgreSQL, and verifies backup and restore. To run the local checks, install the pinned API dependencies with `python -m pip install -r backend/requirements-demo.txt`, run `python -m pytest backend/tests -q` from the repository root, and run `npm ci` followed by `npm run build` in `frontend`. For authenticated integration tests, migrate a disposable loopback PostgreSQL database, set `DATABASE_URL`, `MEDTWIN_AUTH=1`, and `MEDTWIN_STORAGE=postgres`, then run `python -m pytest backend/tests/test_workspace.py -q`. The browser demo requires local frontend and API services and Playwright's Chromium shell.

## AI model scope

The repository includes five public-data research benchmarks and two synthetic workflow models. Their distinct evidence status and safety limits are recorded in [the Project Bible](PROJECT_BIBLE.md), [model scope](docs/model-scope.md), and [model registry](ai/models/registry.json).

## Model governance

The model registry at `ai/models/registry.json` records each artifact's status, documentation, provenance, and warning. Heart disease, diabetes, chronic kidney disease, liver disease, and pneumonia use public-data research models and remain `candidate_unvalidated`. Stroke and sepsis use synthetic demo models. Disease-specific medication suggestions are disabled regardless of model status. See the [heart evaluation report](docs/evaluation_reports/heart_disease.md) and [model governance](docs/model-governance.md).

### Public disease benchmarks

| Model | Training source and positive label | Input groups | Main limitation |
| --- | --- | --- | --- |
| Heart disease | [UCI Cleveland Heart Disease](https://archive.ics.uci.edu/dataset/45/heart+disease), angiographic disease label `num > 0` | Age, sex, chest pain category, resting blood pressure, cholesterol, fasting blood sugar category, resting ECG category | Historical referral cohorts. Performance varied by site, and all Swiss records lacked usable cholesterol. |
| Diabetes | [Pima Indians Diabetes, OpenML 37](https://www.openml.org/d/37), `tested_positive` | Pregnancies, glucose, diastolic blood pressure, skinfold thickness, insulin, BMI, diabetes pedigree function, age | Cohort of adult women of Pima Indian heritage. Generalization to other populations is untested. |
| Chronic kidney disease | [UCI Chronic Kidney Disease](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease), `ckd` | Age, blood pressure, urinalysis, renal blood tests, blood counts, and recorded comorbidities or symptoms | Small single-dataset holdout. The high score may reflect how measurements and labels were collected. |
| Liver disease | [UCI Indian Liver Patient Dataset](https://archive.ics.uci.edu/dataset/225/ilpd), `Selector = 1` | Age, sex code, bilirubin, liver enzymes, total protein, albumin, albumin/globulin ratio | Regional cohort. At the benchmark cutoff, 33 of 41 negative holdout records were classified as positive. |
| Pneumonia | [PneumoniaMNIST](https://zenodo.org/records/10519652), label `1` | 784 grayscale pixels from a 28 × 28 chest X-ray | Low-resolution pediatric images, evaluated on the source benchmark's published test split. |

| Evaluation | Split | Rows | ROC-AUC | Brier score |
| --- | --- | ---: | ---: | ---: |
| Heart, Cleveland | Five-fold out-of-fold | 303 | 0.841 | 0.160 |
| Heart, Hungary | Held-out site | 293 | 0.835 | 0.153 |
| Heart, Switzerland | Held-out site | 123 | 0.764 | 0.157 |
| Heart, VA Long Beach | Held-out site | 200 | 0.684 | 0.186 |
| Diabetes | Within-dataset holdout | 192 | 0.824 | 0.170 |
| Chronic kidney disease | Within-dataset holdout | 100 | 1.000 | 0.009 |
| Liver disease | Within-dataset holdout | 143 | 0.752 | 0.173 |
| Pneumonia | Published benchmark test split | 624 | 0.924 | 0.123 |

The three non-heart tabular models use a seeded stratified 25% holdout and fit preprocessing on training rows. Scores describe different outcomes and populations, so the table is unsuitable for ranking the models. The [API input schemas](ai/diseases/feature_schemas.py) specify accepted fields and ranges. The heart API accepts six legacy fields in addition to the seven used by the fitted model.

From the repository root, with the dependencies in `backend/requirements-demo.txt` installed, run:

```bash
python -m ai.train_heart_benchmark
python -m ai.train_public_diseases
python -m ai.evaluate_heart_exercise
python scripts/evaluate_medication_rules_and_simulation.py
```

The first two commands rebuild the five public-data model artifacts, select decision thresholds from training-only out-of-fold predictions, write metrics, and regenerate all five standard reports. The third reproduces the exploratory exercise-test comparison, which improved point estimates at two sites and worsened them in Switzerland. The fourth regenerates the synthetic medication-rule conformance and twin-simulation reports; these are not estimates of clinical safety or forecasting performance. [Heart report](docs/evaluation_reports/heart_disease.md) · [Four-model reports](docs/evaluation_reports/) · [Medication rules](docs/evaluation_reports/medication_rules.md) · [Simulation](docs/evaluation_reports/digital_twin_simulation.md)

For `POST /predict/pneumonia`, send `{"pixels": [...]}` with 784 integers from 0 to 255 in row-major order. With the official PneumoniaMNIST NPZ file open in NumPy, `data["test_images"][0].ravel().tolist()` yields a sample payload's pixel list. The previous symptom fields are no longer accepted by this endpoint.

In the dashboard, select **Pneumonia** under **Prediction condition** and choose a public benchmark PNG or JPEG. The browser previews the selected image, center-crops it, and converts it to 28 × 28 grayscale pixels. The demo patient's history stores the prediction, model version, review, and a SHA-256 fingerprint of the submitted pixel bytes. The image and pixel array are transient.

## Structure
- backend/: FastAPI service and tests
- ai/: prediction and model-related modules
- docs/: architecture notes

## Run the backend
```bash
python -m pip install -r backend/requirements-demo.txt
PYTHONPATH=.:backend python -m app.migrate
PYTHONPATH=.:backend python -m app.serve
```

The API binds to loopback and defaults to authenticated PostgreSQL. Set `DATABASE_URL` before running the explicit migration command with a migration identity. Start the API with a separate application identity and provision a workspace account. For an isolated JSON-backed synthetic demo, skip the migration command and set `MEDTWIN_AUTH=0`, `MEDTWIN_LOCAL_DEVELOPMENT=1`, and `MEDTWIN_STORAGE=json` before starting. Then open http://localhost:8000/docs for the Swagger UI. To run the dashboard without Docker, open another terminal from the repository root:

```bash
cd frontend
npm ci
npm run dev -- --hostname 127.0.0.1
```

## Local stack with Docker

Copy `.env.example` to `.env`. Set the same local password in `POSTGRES_PASSWORD` and `DATABASE_URL`, then run:

```bash
docker compose up -d --wait db
docker compose run --rm --build --no-deps backend python -m app.migrate
docker compose up --build
```

Open the frontend at http://localhost:3000 and the API at http://localhost:8000/docs. Compose publishes the services on loopback. API startup checks the migration ledger and requires the explicit migration step above. Profiles, imported encounters, vitals, medication events, predictions, and review revisions persist in the `postgres_data` volume. Set `MEDTWIN_AUTH=0` and `MEDTWIN_LOCAL_DEVELOPMENT=1` only for a synthetic, isolated loopback demo. To also use the earlier JSON demo store in the `demo_state` volume, set `MEDTWIN_STORAGE=json`. Keep the Compose bridge isolated and avoid proxies in local-development mode. [Phase 2D.1 deployment handoff](docs/deployment-foundation-phase-2d.1.md)

The default Compose image installs the dependencies for the dashboard and tabular API. Set `MEDTWIN_BACKEND_TARGET=research` before building to include the optional imaging and experiment dependencies.

### Migrate or back up demo data

For an older Compose backend with records stored inside the container, copy `/app/backend/.medtwinai_state.json` out before replacing the container. If records are already in the `demo_state` volume, stop the backend and run the import against that file:

```bash
docker compose stop backend
docker compose run --rm --no-deps backend python -m app.migrate --import-json /var/lib/medtwinai/.medtwinai_state.json
docker compose up -d --wait backend
```

For a standalone JSON file, set `DATABASE_URL` for the destination PostgreSQL instance and run `python -m app.migrate --import-json /path/to/demo.json` from `backend`. Existing PostgreSQL rows are kept on repeat imports. Data in the previous API's in-memory timeline cannot be recovered from a JSON file.

To copy a database backup and verify a restore into a fresh database, run the following with the default Compose database names and user:

```bash
docker compose exec -T db pg_dump -Fc -U medtwinai -d medtwinai -f /tmp/medtwin-demo.backup
docker compose cp db:/tmp/medtwin-demo.backup ./medtwin-demo.backup
docker compose exec -T db createdb -U medtwinai medtwin_restore
docker compose exec -T db pg_restore --exit-on-error -U medtwinai -d medtwin_restore /tmp/medtwin-demo.backup
```

### Signed-in workspace for synthetic data

Sign-in is enabled by default. Start the Compose stack and provision local accounts with the interactive CLI:

```bash
docker compose exec backend python -m app.create_account demo-admin administrator
docker compose exec backend python -m app.create_account demo-reviewer clinician_reviewer
docker compose exec backend python -m app.create_account demo-researcher researcher
```

Sign in at http://localhost:3000. The administrator can import sample records and manage assignments through the API documentation under **workspace access**. Use `PUT /auth/patients/{patient_id}/assignments` with `username` and `allowed` to add or revoke a patient assignment. To record or revoke research consent, use `PUT /auth/patients/{patient_id}/research-consent` with the explicit purpose and `research_allowed`.

| Role | Access |
| --- | --- |
| Administrator | Import and manage synthetic records, assignments, and consent. |
| Clinician reviewer | View assigned patients, run public benchmark predictions for those patients, record reviews, and export assigned records. |
| Researcher | View selected pseudonymous measurements where assignment and purpose-specific consent are active. |

Sessions use secure, HTTP-only cookies. For local HTTP browsers that require it, set `MEDTWIN_AUTH_COOKIE_SECURE=0` only on the loopback synthetic stack. Keep the frontend and API on the same hostname so the browser can use the session cookie. Signed-in API actions record the account, route, patient, timestamp, and result in `medtwin_access_audit`. The signed-in account supplies the reviewer identity.

Review revisions are append-only in PostgreSQL and update the latest-review projection in the same transaction. Legacy reviews and reviews created in explicit unauthenticated demo mode have no verified actor in revision history. Login allows 20 attempts per direct client address per minute and applies per-account backoff capped at 60 seconds. The normal launchers ignore forwarded client headers.

Migration `004_research_purpose.sql` retains legacy consent for audit history. Research access requires an explicit grant with `{"purpose":"longitudinal_measurements","research_allowed":true}` and a patient assignment. Researchers get a separate pseudonymous view with selected measurements and relative observation days. A patient-scoped read rechecks assignment and consent after taking the same lock used by revocation. Previously delivered information remains outside that transaction guarantee.

The backend container runs as UID/GID 10001 with a read-only root filesystem and a separate state volume. Before reusing a JSON demo volume, verify that UID 10001 owns its state directory and files. The runtime deserializes packaged artifacts only after verifying them against `ai/models/release_manifest.json`. Review manifest changes with the corresponding artifact release. The standalone Digital Twin also supports an explicit operator-configured path and digest.

See [medication safety evidence and limits](docs/medication-safety-evidence.md) for chart versus scenario behavior and rule provenance. The Digital Twin shows recorded measurements and historical model categories. What-if medication additions are experimental catalog comparisons, and the API does not estimate treatment effects.

The API limits write request bodies to 8 MiB and login requests to 8 KiB. EHR imports are capped at 500 records and CSV text at 1,048,576 characters. Research imaging accepts single-frame PNG or JPEG up to 4096 pixels per side and 12 million pixels total. ECG inputs require 12 leads with 1,000 finite samples per lead.

Apply `005_clinical_idempotency.sql` for authenticated PostgreSQL retries. Clients may send an `Idempotency-Key` UUID with clinician review, vital, medication-event, clinical-event, allergy-correction, and saved-medication-check writes. Repeat the same key and inputs for a retry. An authorized repeat returns the original response, and reused keys with different inputs return 409. Keys are scoped by actor, route, and resource. The JSON demo and unkeyed requests retain their existing retry behavior. [Research evaluation](docs/evaluation_reports/research_evaluation.md)

## Disease catalog and live demo

The API exposes all supported prediction models through `GET /conditions`. Each catalog item contains its identifier, prediction endpoint, accepted input fields, and a runnable example.

```bash
curl http://127.0.0.1:8000/conditions
```

Public-data predictions return a model confidence signal and pending review. The four tabular models also return feature contributions. Stroke and sepsis use the synthetic demo schema.

```bash
curl -X POST http://127.0.0.1:8000/predict/heart-disease \
  -H "Content-Type: application/json" \
  -d '{"age":62,"sex":1,"cp":0,"trestbps":145,"chol":233,"fbs":1,"restecg":0,"thalach":150,"exang":0,"oldpeak":1.2,"slope":1,"ca":0,"thal":2}'
```

To try the dashboard, open http://localhost:3000 and click **Import records**. Select a demo patient and choose a condition under **Prediction condition**. The diabetes, kidney, and liver forms accept synthetic inputs or a prefilled benchmark example. Running one of these forms saves the submitted values and model version with the result. The pneumonia form uses the image workflow described above. Save a demo review and switch patients to check that each history stays with its own record. The **Export summary** action downloads the selected patient's medication summary.

### Record a clinician review

To exercise the review workflow directly, replace `{prediction_id}` with the ID returned by a heart-risk prediction request.

```bash
curl -X POST http://127.0.0.1:8000/predictions/{prediction_id}/clinician-review \
  -H "Content-Type: application/json" \
  -d '{"clinician_id":"demo-clinician","decision":"accepted","note":"Reviewed for demonstration."}'
```

The dashboard records reviews under the shared `demo-reviewer` identity. Authenticated identities and audit storage are release gates for a clinical deployment.

### Demo digital twin timeline

Create a demo-only profile, then include its `patient_id` in a heart-risk prediction payload. `GET /patients/{patient_id}` returns that profile and its associated prediction history.

```bash
curl -X POST http://127.0.0.1:8000/patients \
  -H "Content-Type: application/json" \
  -d '{"display_name":"Demo patient","age":62,"sex":"not_recorded"}'
```

Use sample or synthetic patient data for the local demo. Imported encounters retain their source and timestamp. Reimporting the same record preserves the existing timeline. Supply a stable patient ID to link separate encounters.

The proposed-medication check recognizes Augmentin and the mapped generic combination names. It lists both verified ingredients, checks recorded allergies against their names, and runs the available amoxicillin catalog rules. The result stays at partial coverage and has no combination-level risk score. [DailyMed product label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=04a31a42-d79e-bbb4-e063-6394a90a63ee)

## Verification

Use **Export twin** to download the selected demo patient's JSON timeline, including medication history, allergy status and reaction history, measurement values with units, measured and recorded timestamps, source provenance, prediction input records, and the latest review for each prediction.

The **Check a proposed medication** panel uses the selected demo patient's active medication list, conditions, recent measurements, and structured allergy record. Allergy status distinguishes unknown, explicitly none known, and known entries with reactions. Matching is limited to exact names and aliases in the displayed drug-catalog version; it does not infer drug-class cross-reactivity. Each result says whether the proposed drug is covered by that catalog. Unsupported drugs have no drug-specific risk or interaction result. Try **amoxicillin** on the prefilled **R. Lee** record to see the prototype interaction finding with warfarin. **Recheck and save** reruns the assessment against the latest saved context and stores the result in the patient's check history and twin export.

From the repository root with the backend dependencies installed:

```bash
python -m pytest backend/tests -q
cd frontend
npm ci
npm run build
```

To run the browser check against a fresh synthetic demo stack, install Chromium for Playwright with `npx playwright install --only-shell chromium` from `frontend`, then run `npm run test:e2e` while the stack is running. CI also recreates the API container during this test to verify that reviews survive container replacement.

See [MVP scope and release gates](docs/mvp-scope.md) for the project completion plan.

## Real MIMIC-like cohort workflow (credentialed, gated)

Medication training supports a real-world chronic-disease cohort path behind an explicit environment gate. This is for institutional datasets such as MIMIC-IV or an approved cohort export. The project will not train on a real cohort unless the operator has explicitly enabled it.

```bash
# 1) Copy the environment template and set only the local values you need.
cp .env.example .env

# 2) Enable the real-data path only in a secure environment.
export MEDTWIN_ALLOW_REAL_COHORT=1
export MEDTWIN_MIMIC_PATH=/path/to/mimic-iv
# or one of these alternative paths:
# export MIMIC_IV_PATH=/path/to/mimic-iv
# export MEDTWIN_REAL_COHORT_PATH=/path/to/prebuilt_cohort.csv

# 3) Train the medication models against the real cohort.
cd /path/to/MedTwinAI
python -m ai.medication.train_real_cohort
```

The loader accepts any of the following environment keys: `MEDTWIN_MIMIC_PATH`, `MEDTWIN_REAL_COHORT_PATH`, `MIMIC_IV_PATH`, or `MIMIC_IV_DATA_DIR`. When the gate is not on, or no real dataset is present, the workflow falls back to the synthetic baseline dataset and records a warning in `ai/models/medication_real_cohort_report.json`.

Do not commit credentials, raw restricted files, or patient identifiers to Git. Keep all real-data training separated from the public repo and only run it in an approved research environment.

## Run tests
```bash
cd backend
pytest -q
```

## Demo notes
The current prototype demonstrates:
- a patient-risk prediction workflow
- public-data research models separately from synthetic-only demo models
- explainable output via feature-based reasoning
- recorded clinician review and patient-specific history
- JSON persistence for standalone demos and PostgreSQL persistence in Compose
- medication rule outcomes bounded by explicit catalog coverage

## Next steps
- complete independent validation for a prespecified intended use
- review model leakage, threshold selection, calibration, uncertainty, and subgroup limitations
- keep the demo journey, evaluation reports, and release checks reproducible
