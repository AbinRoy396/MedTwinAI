import base64
import io
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

import joblib
import pytest
from PIL import Image
from sklearn.dummy import DummyClassifier

from app import main, state_store
from ai import model_artifacts
from backend import digital_twin_api, inference_api
from conftest import test_client as make_client


def test_auth_defaults_on_and_requires_explicit_local_bypass():
    env = dict(os.environ)
    for key in ("MEDTWIN_AUTH", "MEDTWIN_LOCAL_DEVELOPMENT", "MEDTWIN_STORAGE"):
        env.pop(key, None)
    env["PYTHONPATH"] = str(Path(main.__file__).resolve().parents[1])
    command = [sys.executable, "-c", "from app.workspace import AUTH_ENABLED; assert AUTH_ENABLED"]
    assert subprocess.run(command, env=env, capture_output=True).returncode == 0
    result = subprocess.run(command, env={**env, "MEDTWIN_AUTH": "0"}, capture_output=True)
    assert result.returncode != 0
    assert b"requires explicit local development" in result.stderr


def test_local_development_rejects_remote_host_and_peer():
    assert make_client(main.app, base_url="http://external.example").get("/patients").status_code == 403
    assert make_client(main.app, source="198.51.100.3").get("/patients").status_code == 403


@pytest.mark.parametrize("module, port", [(digital_twin_api, 8100), (inference_api, 8000)])
def test_research_launchers_bind_loopback(module, port, monkeypatch):
    import runpy
    import uvicorn

    calls = []
    monkeypatch.setattr(uvicorn, "run", lambda *args, **kwargs: calls.append(kwargs))
    runpy.run_path(module.__file__, run_name="__main__")
    assert calls == [{"host": "127.0.0.1", "port": port, "proxy_headers": False}]
    assert make_client(module.app, source="198.51.100.3").get("/openapi.json").status_code == 403


def test_standalone_only_deserializes_verified_deployment_artifact(tmp_path, monkeypatch):
    artifact_path = tmp_path / "fixture.bin"
    model = DummyClassifier(strategy="constant", constant=1).fit([[20], [30]], [0, 1])
    joblib.dump({"model": model, "feature_names": ["age"], "model_version": "synthetic-fixture"}, artifact_path)
    approved_bytes = artifact_path.read_bytes()
    original_load = joblib.load
    monkeypatch.setattr(digital_twin_api, "STORE_PATH", str(tmp_path / "twins.json"))
    monkeypatch.setenv("MEDTWIN_TWIN_MODEL_PATH", str(artifact_path))
    monkeypatch.setenv("MEDTWIN_TWIN_MODEL_SHA256", "0" * 64)
    seen = []

    def load(stream):
        seen.append(stream.read())
        stream.seek(0)
        return original_load(stream)

    monkeypatch.setattr(joblib, "load", load)
    with pytest.raises(ValueError, match="integrity"):
        digital_twin_api.load_approved_artifact()
    assert seen == []
    monkeypatch.setenv("MEDTWIN_TWIN_MODEL_SHA256", sha256(approved_bytes).hexdigest())
    with make_client(digital_twin_api.app) as client:
        response = client.post("/twin", json={"patient_id": "sample", "snapshot": {"age": 25}})
        assert response.status_code == 200
        assert client.post("/twin/sample/predict", json={"unexpected_option": True}).status_code == 422
        response = client.post("/twin/sample/predict", json={})
        assert response.status_code == 200, response.text
        assert response.json()["model_version"] == "synthetic-fixture"
    assert seen == [approved_bytes]
    assert "model" not in digital_twin_api.PredictRequest.model_fields


def test_request_limits_reject_declared_and_streamed_bodies():
    client = make_client(main.app)
    url = "/ehr/import"
    assert client.post(url, content=b"{", headers={"content-length": "9000000"}).status_code == 413
    chunks = (b"{" * (1024 * 1024) for _ in range(9))
    assert client.post(url, content=chunks, headers={"content-type": "application/json"}).status_code == 413
    assert client.post("/auth/login", content=b"{" * 8193).status_code == 413


def test_ehr_import_limits_json_and_csv():
    client = make_client(main.app)
    assert client.post("/ehr/import", json={"records": [{}] * 501}).status_code == 422
    assert client.post("/ehr/import", json={"csv_text": "a" * (1024 * 1024 + 1)}).status_code == 422
    assert client.post("/ehr/import", json={"csv_text": "patient_id\n" + "synthetic\n" * 501}).status_code == 422
    assert client.post("/ehr/import", json={"csv_text": "patient_id\nsynthetic,extra\n"}).status_code == 422


def test_imaging_validates_image_format_dimensions_and_ecg_samples():
    client = make_client(main.app)
    image = io.BytesIO()
    Image.new("L", (4097, 1)).save(image, format="PNG")
    encoded = base64.b64encode(image.getvalue()).decode()
    for route, extra in (
        ("/analyze/chest-xray", {}), ("/predict/multimodal", {"tabular_data": {}}),
        ("/predict/all-conditions", {}),
    ):
        assert client.post(route, json={**extra, "image_base64": encoded}).status_code == 400
        assert client.post(route, json={**extra, "image_base64": "not base64!"}).status_code == 400
    for route, extra in (
        ("/analyze/ecg", {}), ("/predict/multimodal", {"tabular_data": {}}),
        ("/predict/all-conditions", {}),
    ):
        assert client.post(route, json={**extra, "ecg_signal": [[0.0] * 1001] * 12}).status_code == 422
        assert client.post(route, json={**extra, "ecg_signal": [[1e100] * 1000] + [[0.0] * 1000] * 11}).status_code == 422
    image = io.BytesIO()
    Image.new("L", (4, 4)).save(image, format="JPEG")
    assert main._decode_chest_image(base64.b64encode(image.getvalue()).decode()).size == (4, 4)


def test_unvalidated_fusion_is_unavailable():
    assert main.fusion_model is None
    response = make_client(main.app).post("/predict/multimodal", json={"tabular_data": {}})
    assert response.status_code == 503


def test_optional_imaging_models_cannot_activate_legacy_diagnosis(monkeypatch):
    from types import SimpleNamespace
    def forbidden(*args, **kwargs):
        pytest.fail("withheld model invoked")
    for name in ("ecg_model", "cxr_model", "fusion_model"):
        monkeypatch.setattr(main, name, SimpleNamespace(predict=forbidden))
    client = make_client(main.app)
    image = io.BytesIO()
    Image.new("L", (28, 28)).save(image, format="PNG")
    encoded = base64.b64encode(image.getvalue()).decode()
    for route, payload in (
        ("/analyze/ecg", {"ecg_signal": [[0.0]*1000 for _ in range(12)]}),
        ("/analyze/chest-xray", {"image_base64": encoded}),
        ("/predict/multimodal", {"tabular_data": {}, "image_base64": encoded}),
        ("/predict/all-conditions", {"image_base64": encoded}),
    ):
        response = client.post(route, json=payload)
        assert response.status_code == 503
        assert "withheld" in response.json()["detail"]


def test_local_review_history_retains_each_decision_and_ignores_caller_identity():
    client = make_client(main.app)
    example = next(item["example"] for item in client.get("/conditions").json() if item["id"] == "heart-disease")
    prediction = client.post("/predict/heart-disease", json=example).json()
    prediction_id = prediction["prediction_id"]
    route = f"/predictions/{prediction_id}/clinician-review"
    for decision, note in (("accepted", "First"), ("overridden", "Second")):
        review = client.post(route, json={"decision": decision, "note": note, "clinician_id": "spoof"}).json()
        assert review["clinician_review"]["clinician_id"] is None
    revisions = state_store.snapshot()["review_revisions"][prediction_id]
    assert [(row["actor"], row["decision"], row["note"]) for row in revisions] == [
        (None, "accepted", "First"), (None, "overridden", "Second"),
    ]
    assert all(row["reviewed_at"] and row["prediction_id"] == prediction_id for row in revisions)


def test_local_timeline_update_reads_latest_persisted_state(tmp_path, monkeypatch):
    monkeypatch.setattr(state_store, "STATE_FILE", tmp_path / "workspace.json")
    client = make_client(main.app)
    patient_id = client.post("/digital-twin", json={"display_name": "Synthetic record", "age": 50}).json()["patient_id"]
    route = f"/digital-twin/{patient_id}"
    with state_store.workspace_transaction(write=True):
        state = state_store.snapshot()
        state["twins"][patient_id]["patient"]["allergies"] = ["Synthetic allergen"]
        state_store._write_state(state)
    response = client.post(f"{route}/vitals", json={"vital_type": "heart_rate", "value": 70, "unit": "bpm"})
    assert response.status_code == 200, response.text
    assert state_store._read_state()["twins"][patient_id]["patient"]["allergies"] == ["Synthetic allergen"]


def test_local_file_update_lock_coordinates_separate_processes(tmp_path):
    state = tmp_path / "counter.json"
    state.write_text("0", encoding="utf-8")
    update = """
import sys
from pathlib import Path
from time import sleep
from backend.file_lock import lock_store

state = Path(sys.argv[1])
for _ in range(5):
    with lock_store(state):
        value = int(state.read_text(encoding="utf-8"))
        sleep(0.02)
        state.write_text(str(value + 1), encoding="utf-8")
"""
    root = Path(__file__).resolve().parents[2]
    processes = [subprocess.Popen([sys.executable, "-c", update, str(state)], cwd=root) for _ in range(2)]
    try:
        assert [process.wait(timeout=20) for process in processes] == [0, 0]
    finally:
        for process in processes:
            if process.poll() is None:
                process.kill()
                process.wait()
    assert state.read_text(encoding="utf-8") == "10"


def test_inference_startup_rejects_altered_and_unlisted_artifacts(tmp_path, monkeypatch):
    import json

    artifact = tmp_path / "benign.joblib"
    joblib.dump({"synthetic": True}, artifact)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({artifact.name: sha256(artifact.read_bytes()).hexdigest()}), encoding="utf-8")
    monkeypatch.setattr(model_artifacts, "MODEL_ROOT", tmp_path)
    monkeypatch.setattr(model_artifacts, "MANIFEST", manifest)
    monkeypatch.setattr(inference_api, "_model", None)
    monkeypatch.setattr(inference_api, "MODEL_PATH", str(artifact))
    artifact.write_bytes(b"altered synthetic fixture")
    with pytest.raises(model_artifacts.ArtifactVerificationError, match="integrity"):
        with make_client(inference_api.app):
            pass
    manifest.write_text("{}", encoding="utf-8")
    with pytest.raises(model_artifacts.ArtifactVerificationError, match="not approved"):
        with make_client(inference_api.app):
            pass
