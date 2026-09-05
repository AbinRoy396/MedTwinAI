# MedTwinAI

An explainable and trustworthy multimodal digital twin prototype for personalized healthcare decision support.

## Project Status
This repository now contains a working MVP with:
- a FastAPI backend for risk prediction and explanation
- a trained machine learning model for heart-risk-style prediction
- pytest coverage for the prediction pipeline
- documentation for the proposed architecture

## AI model scope

The first validated ML use case is heart-risk decision support. Its intended use, safety limits, target definition, model-selection criteria, and dataset-governance rules are defined in [the model scope](docs/model-scope.md). The current small demonstration models are not clinically validated.

## Model governance

The model registry at `ai/models/registry.json` is the source of truth for each artifact's status, documentation, provenance, and warning. Heart Disease is a `candidate_unvalidated` model pending a leakage audit and independent validation. All other disease models are `synthetic_demo` models: their responses are deliberately labelled as demos, receive a zero trust score, and cannot drive disease-specific medication recommendations. See [model governance](docs/model-governance.md).

## Structure
- backend/: FastAPI service and tests
- ai/: prediction and model-related modules
- docs/: architecture notes

## Run the backend
```bash
cd backend
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Then open http://127.0.0.1:8000/docs for the Swagger UI.

## Phase 1 stack (Docker)

Phase 1 provides a Next.js/Tailwind frontend, FastAPI backend, and PostgreSQL service. Copy `.env.example` to `.env`, change the local password, then run:

```bash
docker compose up --build
```

Open the frontend at http://localhost:3000, the API at http://localhost:8000/docs, and PostgreSQL on port 5432. The database connection and container setup are ready; persistent patient tables and migrations are introduced in Phase 2.

## Disease catalog and live demo

The API exposes all supported prediction models through `GET /conditions`. Each catalog item contains its identifier, prediction endpoint, accepted input fields, and a runnable example.

```bash
curl http://127.0.0.1:8000/conditions
```

Predictions now use a versioned response schema: `prediction_id`, `condition`, `prediction`, `trust`, `clinical_summary`, `top_contributors`, `recommendation`, and `clinician_review`. The compact `trust` object makes the prototype's model-confidence signal explicit and includes a clinical-use disclaimer. A new prediction is always marked `pending` clinician review.

```bash
curl -X POST http://127.0.0.1:8000/predict/heart-disease \
  -H "Content-Type: application/json" \
  -d '{"age":62,"bmi":31.2,"systolic_bp":158,"cholesterol":245,"glucose":160,"smoking":1,"exercise":0,"family_history":1}'
```

To try all supported conditions in the browser, start the backend and open `frontend/index.html` (or serve the `frontend` directory with a simple static server). The page loads `/conditions`, fills in each condition's example input, and displays the live prediction JSON. The interactive API documentation is also available at `/docs`.

### Record a clinician review

The MVP provides a small in-memory review workflow so the clinical-decision-support boundary is visible in the demo. Replace `{prediction_id}` with the ID returned by a prediction request.

```bash
curl -X POST http://127.0.0.1:8000/predictions/{prediction_id}/clinician-review \
  -H "Content-Type: application/json" \
  -d '{"clinician_id":"demo-clinician","decision":"accepted","note":"Reviewed for demonstration."}'
```

Review records disappear when the API restarts. Authentication, permanent audit storage, and patient records are intentionally deferred until the prototype has a proper database and security design.

### Demo digital twin timeline

Create a demo-only profile, then include its `patient_id` in any prediction payload. `GET /patients/{patient_id}` returns that profile and its associated prediction timeline.

```bash
curl -X POST http://127.0.0.1:8000/patients \
  -H "Content-Type: application/json" \
  -d '{"display_name":"Demo patient","age":62,"sex":"not_recorded"}'
```

Do not submit real patient-identifying information: profiles and timelines are kept only in memory and are deleted when the API restarts.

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
- a trained model instead of a hand-written heuristic
- explainable output via feature-based reasoning
- confidence-aware recommendations for clinician review
- local persistence for demo patients and clinician reviews in `.medtwinai_state.json`

## Next steps
- add SHAP-based explainability
- connect a richer patient profile
- extend the model to support more clinical use cases
- improve documentation for the report and viva
