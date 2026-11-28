"""
Simple FastAPI inference server for Phase 4.
Exposes /predict (POST) and /metrics (Prometheus) endpoints.

Run locally for testing:
  pip install fastapi uvicorn torch prometheus-client
  python backend\inference_api.py

Environment variables:
  MODEL_PATH - model file to load (defaults to ai/models/cxr_model_chexpert.pt)
"""
import os
import json
from typing import List
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

MODEL_PATH = os.environ.get('MODEL_PATH', 'ai/models/cxr_model_chexpert.pt')

app = FastAPI(title='MedTwinAI Inference API (Phase 4)')

# Prometheus metrics
try:
    from prometheus_client import Counter, Gauge, generate_latest, CONTENT_TYPE_LATEST
    PRED_COUNTER = Counter('inference_requests_total', 'Total inference requests')
    LAST_LATENCY = Gauge('inference_last_latency_seconds', 'Last inference latency (s)')
except Exception:
    PRED_COUNTER = None
    LAST_LATENCY = None
    generate_latest = None
    CONTENT_TYPE_LATEST = 'text/plain; version=0.0.4'

class PredictRequest(BaseModel):
    instances: List[List[float]]

class PredictResponse(BaseModel):
    predictions: List[int]
    probabilities: List[List[float]] = None

# Lazy model load
_model = None


def load_model(path):
    global _model
    if _model is not None:
        return _model
    try:
        import torch
        _model = torch.load(path, map_location='cpu')
        _model.eval()
        return _model
    except Exception:
        # Try joblib sklearn model
        try:
            import joblib
            _model = joblib.load(path)
            return _model
        except Exception as e:
            raise RuntimeError(f'Failed to load model from {path}: {e}')


@app.on_event('startup')
def startup_event():
    try:
        load_model(MODEL_PATH)
        app.state.model_loaded = True
    except Exception as e:
        app.state.model_loaded = False
        app.state.model_load_error = str(e)
        print('Model load failed at startup:', e)


@app.get('/health')
def health():
    return {'status': 'ok', 'model_loaded': app.state.model_loaded}


@app.post('/predict', response_model=PredictResponse)
def predict(req: PredictRequest):
    if not getattr(app.state, 'model_loaded', False):
        raise HTTPException(status_code=503, detail={'model_loaded': False, 'error': app.state.model_load_error})
    import time
    from math import isfinite
    t0 = time.time()
    model = load_model(MODEL_PATH)
    X = req.instances
    # Basic validation
    if not isinstance(X, list) or len(X) == 0:
        raise HTTPException(status_code=400, detail='instances must be a non-empty list')
    try:
        import numpy as np
        arr = np.array(X, dtype=float)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f'Invalid input array: {e}')

    preds = []
    probs = None
    try:
        import torch
        with torch.no_grad():
            t = torch.tensor(arr, dtype=torch.float32)
            out = model(t)
            if isinstance(out, (list, tuple)):
                out = out[0]
            import torch.nn.functional as F
            p = F.softmax(out, dim=1).cpu().numpy().tolist()
            preds = [int(p_i.index(max(p_i))) for p_i in p]
            probs = p
    except Exception:
        # try sklearn-style
        try:
            if hasattr(model, 'predict_proba'):
                probs = model.predict_proba(arr).tolist()
                preds = [int(p.index(max(p))) for p in probs]
            else:
                preds = model.predict(arr).tolist()
        except Exception as e:
            raise HTTPException(status_code=500, detail=f'Inference failure: {e}')

    latency = time.time() - t0
    if PRED_COUNTER:
        PRED_COUNTER.inc()
    if LAST_LATENCY:
        LAST_LATENCY.set(latency)

    return {'predictions': preds, 'probabilities': probs}


@app.get('/metrics')
def metrics():
    if generate_latest is None:
        return 'prometheus_client not installed'
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


if __name__ == '__main__':
    import uvicorn
    uvicorn.run('backend.inference_api:app', host='0.0.0.0', port=8000, reload=False)
