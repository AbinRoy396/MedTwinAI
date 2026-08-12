# MedTwinAI MVP Architecture

## Overview
The prototype demonstrates a trustworthy clinical decision support workflow using a simple multimodal-inspired risk prediction API.

## Components
- Frontend: lightweight HTML/JavaScript interface for entering patient indicators.
- Backend: FastAPI service exposing `/health` and `/predict` endpoints.
- AI layer: interpretable risk heuristic model with explanation and confidence outputs.
- Evaluation: pytest-based API tests to validate core behavior.

## Future extensions
- Replace heuristic scoring with a trained ML model.
- Integrate SHAP or LIME explanations.
- Add longitudinal health timeline visualization.
- Introduce clinician feedback logging.
