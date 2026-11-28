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
from typing import Any, Dict
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

STORE_PATH = 'digital_twin/store.json'

app = FastAPI(title='MedTwinAI Digital Twin API')

class TwinCreateRequest(BaseModel):
    patient_id: str
    snapshot: Dict[str, Any]

class PredictRequest(BaseModel):
    # optional: specify model path or prediction type
    model: str = None

class SimulateRequest(BaseModel):
    horizon: int = 12
    interventions: Dict[str, Any] | list[Dict[str, Any]] | None = None
    seed: int = 42
    samples: int = 1

# simple file-backed store
def _load_store():
    if not os.path.exists(STORE_PATH):
        return {}
    with open(STORE_PATH, 'r') as f:
        return json.load(f)

def _save_store(store):
    os.makedirs(os.path.dirname(STORE_PATH), exist_ok=True)
    with open(STORE_PATH, 'w') as f:
        json.dump(store, f, indent=2)

@app.post('/twin')
def create_twin(req: TwinCreateRequest):
    store = _load_store()
    store[req.patient_id] = req.snapshot
    _save_store(store)
    return {'status': 'ok', 'patient_id': req.patient_id}

@app.get('/twin/{patient_id}')
def get_twin(patient_id: str):
    store = _load_store()
    if patient_id not in store:
        raise HTTPException(status_code=404, detail='twin not found')
    return {'patient_id': patient_id, 'snapshot': store[patient_id]}

@app.post('/twin/{patient_id}/predict')
def predict_twin(patient_id: str, req: PredictRequest):
    store = _load_store()
    if patient_id not in store:
        raise HTTPException(status_code=404, detail='twin not found')
    snapshot = store[patient_id]
    # A trained artifact carries its feature order and evaluation metadata.
    model_path = req.model or 'ai/models/digital_twin_global.pkl'
    if os.path.exists(model_path):
        try:
            import joblib
            artifact = joblib.load(model_path)
            if isinstance(artifact, dict) and 'model' in artifact and 'feature_names' in artifact:
                from digital_twin.pipeline import predict_artifact
                return predict_artifact(artifact, snapshot)
            return {'prediction': None, 'reason': 'legacy artifact rejected: retrain with digital_twin.train_twin'}
        except Exception as e:
            return {'prediction': None, 'error': str(e)}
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
        return {'trajectory': traj, 'clinical_use': 'research_only_not_for_diagnosis_or_treatment'}
    else:
        # fallback: return repeated last vitals
        vitals = snapshot.get('vitals', []) if isinstance(snapshot, dict) else []
        last = vitals[-1] if len(vitals)>0 else {}
        traj = [{'t': i, 'state': last} for i in range(req.horizon+1)]
        return {'trajectory': traj}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run('backend.digital_twin_api:app', host='0.0.0.0', port=8100, reload=False)
