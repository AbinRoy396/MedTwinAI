# MedTwin AI -- Project Bible (Starter Edition)

Version: 1.0

## Vision

MedTwin AI is an Explainable and Trustworthy Multimodal Digital Twin
Platform for Personalized Healthcare and Clinical Decision Support.

## Problem Statement

Hospitals already store patient records, but clinicians still face
fragmented data, time-consuming review, and limited AI-assisted decision
support. MedTwin AI provides an AI layer that integrates patient data,
predicts clinical risk, explains predictions, and supports clinicians.

## Objectives

-   Build a patient Digital Twin
-   Integrate multimodal healthcare data
-   Predict disease risk for one use case
-   Provide explainable AI
-   Estimate prediction confidence
-   Support clinicians rather than replace them

## Scope

Included: - Web application - Digital Twin prototype - One disease
prediction model - Explainable AI - Trustworthy AI

Excluded: - Drug discovery - Replacing clinicians - Real hospital
deployment - Every disease

## Core Modules

1.  Authentication
2.  Patient Management
3.  Digital Twin
4.  Disease Prediction
5.  Explainable AI
6.  Trustworthy AI
7.  Clinical Decision Support
8.  Health Timeline

## Software Requirements

### Operating system and development tools

- Ubuntu 24.04 LTS or Windows 11 with WSL2
- Git and GitHub for version control and collaboration
- Visual Studio Code (recommended editor)
- Docker Engine and Docker Compose for running the frontend, API, and database together; local development can also run these components separately
- Python 3.10 or newer for the backend and machine-learning code
- Node.js and npm for frontend development (use a Node.js release supported by the installed Next.js version)

### Application stack

- Frontend: React 19, Next.js 15, TypeScript, and Tailwind CSS 3
- Backend: FastAPI REST API, served with Uvicorn; Pydantic for request and response validation
- Database: PostgreSQL 16; SQLAlchemy and Psycopg for Python database access
- Machine learning: Python, scikit-learn, and PyTorch; Random Forest and other scikit-learn models are used in the current code. XGBoost is an option for future model work, not a required dependency in the current setup.
- Explainability: SHAP and LIME are included in the backend dependencies for model explanations
- Data processing and model utilities: NumPy, Pandas, and Joblib
- Imaging and signal processing research: TorchVision, WFDB, OpenCV, Pillow, and scikit-image
- Experiment tracking and analysis: MLflow, Jupyter, Matplotlib, and Seaborn
- Testing: pytest and HTTPX

### Data and access requirements

- The prototype can run with its included/demo data and does not require hospital connectivity.
- EHR, laboratory, physiological, imaging, and medication datasets are inputs for research or future integrations; they are not all required to run the MVP.
- MIMIC-IV and other restricted healthcare datasets require the applicable credentialing, training, and data-use approval before access. Do not put identifiable patient data or restricted datasets in the public repository.
- A stable Internet connection is useful for installing dependencies, accessing GitHub, and obtaining approved datasets. The local app can run without continuous Internet access after setup.

### Tech stack summary

Frontend: React, Next.js, TypeScript, Tailwind CSS  
Backend: Python, FastAPI, Uvicorn, Pydantic  
Database: PostgreSQL, SQLAlchemy, Psycopg  
AI/ML: scikit-learn, PyTorch, SHAP, LIME  
Containers: Docker, Docker Compose

## Hardware Requirements

### Minimum for local application development

- 4-core 64-bit processor
- 8 GB RAM
- 20 GB free storage for source code, dependencies, containers, and small demo datasets
- Stable Internet connection for initial setup and source/data downloads
- GPU: not required for the web application or small tabular prediction models

### Recommended for ML and multimodal experimentation

- 4-core or better processor (8 or more cores is helpful for data processing)
- 16 GB RAM or more
- 50 GB or more free storage; larger datasets and model checkpoints require additional space
- Optional NVIDIA GPU with CUDA support for faster PyTorch imaging or multimodal model training; CPU training remains possible but may be slower

These are development-machine guidelines, not production deployment specifications. Storage needs depend heavily on the size and terms of use of the selected datasets.

## Trustworthy AI

Every prediction includes: - Prediction - Confidence score - Evidence -
Explanation - Clinician confirmation

## Datasets

-   UCI Heart Disease
-   Pima Diabetes
-   MIMIC-IV
-   PTB-XL
-   CheXpert

## Future Work

-   Hospital integration
-   Wearables
-   Multiple diseases
-   Medical imaging

This is a starter Project Bible and should be expanded during
development.
