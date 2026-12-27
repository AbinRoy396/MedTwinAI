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
