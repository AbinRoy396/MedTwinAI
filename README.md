# MedTwinAI

An explainable and trustworthy multimodal digital twin prototype for personalized healthcare decision support.

## Project Status
This repository now contains a working MVP with:
- a FastAPI backend for risk prediction and explanation
- a trained machine learning model for heart-risk-style prediction
- pytest coverage for the prediction pipeline
- documentation for the proposed architecture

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

## Next steps
- add SHAP-based explainability
- connect a richer patient profile
- extend the model to support more clinical use cases
- improve documentation for the report and viva

