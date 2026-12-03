"""
FastAPI endpoints for digital twin operations:
- /twin (POST) create or upsert a patient snapshot
- /twin/{patient_id}/predict (POST) run prediction using baseline or stored model
- /twin/{patient_id}/simulate (POST) simulate future trajectory

Storage is file-based (digital_twin/store.json) for local research use. Replace
it with an authenticated, audited database before handling any real records.
"""
import os
import json
from pathlib import Path
from typing import Any, Dict
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from backend.request_limits import LoopbackOnly, RequestSizeLimit
from backend.file_lock import lock_store
from ai.model_artifacts import load_verified_joblib

STORE_PATH = 'digital_twin/store.json'

app = FastAPI(title='MedTwinAI Digital Twin API')
app.add_middleware(RequestSizeLimit)
app.add_middleware(LoopbackOnly)


def load_approved_artifact():
    path = os.getenv("MEDTWIN_TWIN_MODEL_PATH")
    digest = os.getenv("MEDTWIN_TWIN_MODEL_SHA256")
    if path is None and digest is None:
        return None
    if not path or not Path(path).is_absolute() or not digest or len(digest) != 64:
        raise ValueError("Configure an absolute model path and its SHA-256 digest.")
    artifact = load_verified_joblib(path, deployment_digest=digest)
    if not isinstance(artifact, dict) or not {"model", "feature_names"} <= artifact.keys():
        raise ValueError("Configured model artifact has an unsupported format.")
    return artifact


@app.on_event("startup")
def configure_model():
    app.state.artifact = load_approved_artifact()

class TwinCreateRequest(BaseModel):
    patient_id: str
    snapshot: Dict[str, Any]

class PredictRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

class SimulateRequest(BaseModel):
    horizon: int = Field(default=12, ge=1, le=365)
    interventions: Dict[str, Any] | list[Dict[str, Any]] | None = None
    seed: int = 42
    samples: int = Field(default=1, ge=1, le=100)

# simple file-backed store
def _load_store():
    if not os.path.exists(STORE_PATH):
        return {}
    with open(STORE_PATH, 'r', encoding="utf-8") as f:
        return json.load(f)

def _save_store(store):
    temporary = Path(STORE_PATH).with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as f:
        json.dump(store, f, indent=2)
    temporary.replace(STORE_PATH)

@app.post('/twin')
def create_twin(req: TwinCreateRequest):
    with lock_store(Path(STORE_PATH)):
        store = _load_store()
        store[req.patient_id] = req.snapshot
        _save_store(store)
    return {'status': 'ok', 'patient_id': req.patient_id}

@app.get('/twin/{patient_id}')
def get_twin(patient_id: str):
    with lock_store(Path(STORE_PATH)):
        store = _load_store()
    if patient_id not in store:
        raise HTTPException(status_code=404, detail='twin not found')
    return {'patient_id': patient_id, 'snapshot': store[patient_id]}

@app.post('/twin/{patient_id}/predict')
def predict_twin(patient_id: str, req: PredictRequest):
    with lock_store(Path(STORE_PATH)):
        store = _load_store()
    if patient_id not in store:
        raise HTTPException(status_code=404, detail='twin not found')
    snapshot = store[patient_id]
    # A trained artifact carries its feature order and evaluation metadata.
    if app.state.artifact is not None:
        from digital_twin.pipeline import predict_artifact
        return predict_artifact(app.state.artifact, snapshot)
    # fallback: return simple risk heuristic
    hr = None
    if isinstance(snapshot, dict) and 'vitals' in snapshot and len(snapshot['vitals'])>0:
        hr = snapshot['vitals'][-1].get('heart_rate')
    risk = 0.5
    if hr is not None and hr > 110:
        risk = 0.9
    return {
        'prediction': 'heuristic',
        'risk_score': risk,
        'clinical_use': 'research_only_not_for_diagnosis_or_treatment',
    }

@app.post('/twin/{patient_id}/simulate')
def simulate_twin(patient_id: str, req: SimulateRequest):
    with lock_store(Path(STORE_PATH)):
        store = _load_store()
    if patient_id not in store:
        raise HTTPException(status_code=404, detail='twin not found')
    snapshot = store[patient_id]
    # Use the simple simulator in digital_twin/simulation_engine.py if present
    sim_mod = None
    try:
        from digital_twin import simulation_engine as sim_mod
    except Exception:
        sim_mod = None
    if sim_mod is not None:
        traj = sim_mod.simulate_trajectory(snapshot, horizon=req.horizon, interventions=req.interventions, seed=req.seed, samples=req.samples)
        return {
            "trajectory": traj,
            "evidence_status": "experimental_unvalidated",
            "clinical_use": "research_only_not_for_diagnosis_or_treatment",
            "methodology": "Synthetic mean reversion with user-supplied adjustments. Clinical treatment effects are unavailable.",
        }
    else:
        # fallback: return repeated last vitals
        if req.interventions or req.samples != 1:
            raise HTTPException(503, "Interventions and stochastic samples require the research simulator.")
        vitals = snapshot.get('vitals', []) if isinstance(snapshot, dict) else []
        last = vitals[-1] if len(vitals)>0 else {}
        traj = [{'t': i, 'state': last} for i in range(req.horizon+1)]
        return {"trajectory": traj, "evidence_status": "experimental_unvalidated", "methodology": "Persistence baseline."}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='127.0.0.1', port=8100, proxy_headers=False)
