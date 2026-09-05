# MedTwinAI Project Analysis Summary

## Overview
MedTwinAI is an explainable and trustworthy multimodal digital twin prototype for personalized healthcare decision support. It's designed to integrate patient data, predict clinical risk, explain predictions, and support clinicians rather than replace them.

## Project Structure

### Core Components
1. **Backend**: FastAPI service with RESTful API endpoints
2. **AI Layer**: Machine learning models for disease prediction and explainability
3. **Frontend**: Web interface (Next.js/Tailwind CSS)
4. **Documentation**: Architecture, governance, and scope documentation

## Key Files and Directories

### Backend (`backend/`)
- `Dockerfile`: Container configuration for the backend service
- `requirements.txt`: Python dependencies including FastAPI, Pydantic, SQLAlchemy, MLflow, scikit-learn, torch, etc.
- `app/main.py`: Main FastAPI application with all API endpoints
- `app/database.py`: Database connection setup using SQLAlchemy
- `app/config.py`: Configuration management

### AI Layer (`ai/`)
- **Training and Data Preparation**:
  - `train.py`: Training script for ECG, CXR, fusion, and tabular models
  - `prepare_data.py`: Dataset preparation and download scripts
  - `model_registry.py`: Model governance registry

- **Disease Prediction Models** (`ai/diseases/`):
  - Individual model files for each disease: heart_disease.py, diabetes.py, etc.
  - `models.py`: Shared model components
  - `feature_schemas.py`: Feature validation schemas

- **Imaging Models** (`ai/imaging/`):
  - ECG models (ECGModel)
  - Chest X-ray models (ChestXrayModel)
  - Multimodal fusion models (MultimodalFusionModel)
  - Report summarization components

- **Digital Twin Functionality** (`ai/digital_twin/`):
  - `models.py`: Digital twin timeline data structures
  - Patient profiles, risk trajectories, medication tracking

- **Tabular Models** (`ai/tabular/`):
  - Explainability components using SHAP/LIME

- **Medication Assessment** (`ai/medication/`):
  - Medication safety assessment functionality

- **Drug Database** (`ai/drugs/`):
  - Drug interaction database and safety guidelines

### Documentation (`docs/`)
- `architecture.md`: System architecture overview
- `model-governance.md`: Model governance policies and status definitions
- `model-scope.md`: Specific scope for heart-disease model

### Frontend (`frontend/`)
- Next.js application structure
- React components for UI elements
- Dockerfile for containerization

## Key Features

### Clinical Decision Support
- Risk prediction for multiple conditions (heart disease, diabetes, kidney disease, etc.)
- Explainable AI with feature-based reasoning
- Confidence-aware recommendations requiring clinician review
- Digital twin functionality for longitudinal patient tracking

### Model Governance
- Model registry in `ai/models/registry.json` 
- Status definitions: `candidate_unvalidated`, `synthetic_demo`, `validated`
- Current models are primarily `synthetic_demo` or `candidate_unvalidated`
- Explicit clinical warnings and disclaimers in predictions

### Technical Stack
- **Backend**: FastAPI, Uvicorn, Pydantic
- **Database**: SQLAlchemy (PostgreSQL planned for Phase 2)
- **AI/ML**: PyTorch, Scikit-learn, MLflow, SHAP, LIME
- **Frontend**: Next.js, React, Tailwind CSS
- **Data Processing**: Pandas, NumPy, OpenCV, wfdb

## API Endpoints (from backend/app/main.py)

### Prediction Endpoints
- `GET /conditions`: List all supported prediction models
- `POST /predict/{condition}`: Make disease risk predictions
- `GET /predictions/{prediction_id}/clinician-review`: Record clinician reviews

### Digital Twin Endpoints  
- `POST /patients`: Create patient profiles
- `GET /patients/{patient_id}`: Retrieve patient timeline
- `GET /digital-twin/{patient_id}/risk-trajectory/{condition}`: Get risk trajectory
- `POST /digital-twin/{patient_id}/what-if`: Run what-if scenarios

## Data Sources and Models

### Datasets Used
- UCI Heart Disease (tabular)
- PTB-XL ECG dataset 
- CheXpert Chest X-ray dataset
- Synthetic datasets for development/testing

### Model Types
1. **Tabular models**: Random Forest classifiers for heart disease, diabetes, etc.
2. **ECG models**: PyTorch-based deep learning models
3. **Chest X-ray models**: DenseNet121-based classifiers  
4. **Multimodal fusion**: Combined model using ECG and CXR inputs
5. **Drug safety**: Interaction and contraindication analysis

## Architecture Highlights

### Trustworthy AI Principles
- Every prediction includes: Prediction, Confidence score, Evidence, Explanation, Clinician confirmation
- Explicit warnings for synthetic/demo models
- Requires clinician review for all predictions
- Model governance prevents overstatement of capabilities

### Security and Privacy
- No real patient data storage in MVP (in-memory only)
- Clear separation between demo and production models
- Explicit safety boundaries and exclusions

## Development Status
- MVP with working backend API
- Trained demonstration models (not clinically validated)
- pytest coverage for prediction pipeline
- Docker-based deployment support
- Phase 1 implementation complete, planning for Phase 2 database integration

This project represents a prototype clinical decision support system that emphasizes explainability, trustworthiness, and clinician collaboration rather than autonomous medical decision-making.