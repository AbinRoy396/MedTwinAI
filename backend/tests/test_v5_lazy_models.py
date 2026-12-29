from concurrent.futures import ThreadPoolExecutor
from threading import Lock
from types import SimpleNamespace
import pytest

from ai.lazy_disease import LazyDiseaseModel, ModelUnavailable


def test_lazy_load_concurrent_requests_once():
    calls = []
    def factory():
        calls.append(1)
        return SimpleNamespace(predict=lambda payload: payload["value"])
    model = LazyDiseaseModel(factory)
    assert calls == []
    with ThreadPoolExecutor(8) as pool:
        values = list(pool.map(lambda v: model.predict({"value": v}), range(100)))
    assert values == list(range(100)) and calls == [1]


def test_lazy_failure_is_redacted_and_retried():
    calls = []
    def factory():
        calls.append(1)
        if len(calls) == 1:
            raise OSError("private fixture path")
        return SimpleNamespace(predict=lambda _: 4)
    model = LazyDiseaseModel(factory)
    with pytest.raises(ModelUnavailable, match="^Model unavailable.$"):
        model.predict({})
    assert model.predict({}) == 4
    assert len(calls) == 2


def test_model_failure_is_redacted_and_does_not_return_cached_result():
    def predict(payload):
        if payload:
            raise ValueError("private input")
        return 7
    model = LazyDiseaseModel(lambda: SimpleNamespace(predict=predict))
    assert model.predict({}) == 7
    with pytest.raises(ModelUnavailable, match="^Model unavailable.$"):
        model.predict({"private": 1})


def test_unavailable_adapter_has_safe_http_response(monkeypatch):
    from app import main
    from conftest import test_client
    def factory():
        raise FileNotFoundError("private fixture")
    monkeypatch.setattr(main, "diabetes_model", LazyDiseaseModel(factory))
    payload = dict(pregnancies=2, glucose=100, blood_pressure=75, skin_thickness=20,
                   insulin=80, bmi=26, diabetes_pedigree=.4, age=47)
    response = test_client(main.app).post("/predict/diabetes", json=payload)
    assert response.status_code == 503
    assert response.json() == {"detail": "Research model unavailable."}


def test_approved_artifact_change_invalidates_loaded_adapter(tmp_path, monkeypatch):
    import json
    from hashlib import sha256
    from ai import lazy_disease, model_artifacts
    path = tmp_path / "fixture.joblib"
    manifest = tmp_path / "manifest.json"
    authorized = b"synthetic fixture"
    path.write_bytes(authorized)
    manifest.write_text(json.dumps({path.name: sha256(authorized).hexdigest()}))
    monkeypatch.setattr(model_artifacts, "MODEL_ROOT", tmp_path)
    monkeypatch.setattr(model_artifacts, "MANIFEST", manifest)
    monkeypatch.setattr(lazy_disease, "MODEL_ROOT", tmp_path)
    monkeypatch.setattr(lazy_disease, "get_model_metadata", lambda _: {"artifact": path.name})
    monkeypatch.setattr(lazy_disease, "contract", lambda _: {"sha256": sha256(authorized).hexdigest()})
    monkeypatch.setattr(lazy_disease, "validate_adapter", lambda *_, **__: None)
    loads = []
    def factory():
        loads.append(1)
        return SimpleNamespace(predict=lambda _: 7)
    model = LazyDiseaseModel.approved(factory, "fixture")
    assert model.availability() == "checksum_verified"
    assert loads == []
    assert model.predict({}) == 7
    assert model.availability() == "initialized"
    path.write_bytes(b"modified")
    assert model.availability() == "unavailable"
    with pytest.raises(ModelUnavailable):
        model.predict({})
    path.write_bytes(authorized)
    assert model.predict({}) == 7
    assert loads == [1, 1]


def test_bounded_admission_recovers_after_rejected_request():
    from threading import Event
    from concurrent.futures import ThreadPoolExecutor
    from ai.lazy_disease import ModelBusy
    entered, release = Event(), Event()
    def predict(_):
        entered.set()
        assert release.wait(5)
        return 1
    model = LazyDiseaseModel(lambda: SimpleNamespace(predict=predict), max_pending=1)
    with ThreadPoolExecutor(1) as pool:
        pending = pool.submit(model.predict, {})
        try:
            assert entered.wait(5)
            with pytest.raises(ModelBusy):
                model.predict({})
        finally:
            release.set()
        assert pending.result() == 1
    assert model.predict({}) == 1
