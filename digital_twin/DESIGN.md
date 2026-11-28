MedTwinAI — Digital Twin Design (Phase 1 of Digital Twin work)

Goal
----
Create a patient-centric digital twin capability that can:
- Construct a per-patient state representation from EHR/cohort data
- Produce individualized predictions (risk scores, endpoints)
- Simulate counterfactual trajectories under candidate interventions
- Expose an API and optional UI for clinicians/researchers
- Integrate into CI/CD, model registry, and monitoring (continuous evaluation)

Phased plan
-----------
Phase A — Design & Data Schema
- Define canonical patient snapshot schema for inputs and outputs
- Decide time-series representation (fixed-length windows, irregular timestamps)
- Map existing dataset columns to schema and provide converters

Phase B — Modeling Pipeline
- Implement train_twin.py: support per-patient fine-tuning or personalization layers
- Provide baseline model (global) and personalization adapters
- Unit tests and evaluation harness (reuse phase4 evaluation)

Phase C — Simulation Engine
- Implement a simulation engine that can run forward trajectories using learned dynamics
- Support interventions as modifications to treatment-related features
- Provide stochastic sampling to quantify uncertainty

Phase D — API & UI Integration
- Build a FastAPI service with endpoints to create twins, predict, and simulate
- Secure endpoints and include audit logging
- Optional lightweight UI for visualization (dashboard)

Phase E — Registry, CI/CD, Monitoring
- Register models in MLflow, add retrain workflows, and monitoring alerts
- Instrument metrics for prediction drift and simulation quality

Security & Privacy
------------------
- All PHI must remain within institutional boundaries; the code supports file-based and configurable backends but must be deployed in a secure environment
- Audit logging of all requests and simulation runs
- Access controls and RBAC are out-of-scope for this initial skeleton but must be added before clinical use

Files created in this skeleton
-----------------------------
- digital_twin/schema/patient_schema.yaml — canonical schema
- digital_twin/train_twin.py — modeling pipeline skeleton
- digital_twin/simulation_engine.py — simple simulator
- backend/digital_twin_api.py — FastAPI endpoints for twin creation, prediction, simulation

Next steps (short-term)
-----------------------
1. Map ai/data/real_cohort CSV columns to the patient schema
2. Implement data converters and small synthetic dataset for integration tests
3. Implement a personalization adapter (e.g., fine-tune last layer or use patient embeddings)
4. Add unit tests and CI runs for the pipeline
