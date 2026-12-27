import numpy as np
import pandas as pd
import pytest
from types import SimpleNamespace

from ai.medication import verified_inference as med


def bundle(classes, labels, probabilities):
    model = SimpleNamespace(
        classes_=classes, predict_proba=lambda _: np.array([probabilities])
    )
    return dict(model=model, labels=labels, feature_names=["age"])


def test_fitted_order_not_display_order():
    data = bundle(["high", "low", "moderate"], med.ADR_LABELS, [0.7, 0.2, 0.1])
    assert med._probabilities(data, pd.Series({"age": 40}), med.ADR_LABELS) == dict(
        low=0.2, moderate=0.1, high=0.7
    )


@pytest.mark.parametrize("key", ["labels", "feature_names"])
def test_mapping_keys_cannot_impersonate_model_metadata(key):
    data = bundle(med.ADR_LABELS, med.ADR_LABELS, [0.7, 0.2, 0.1])
    data[key] = dict.fromkeys(data[key])
    with pytest.raises(med.MedicationEvidenceError):
        med._probabilities(data, pd.Series({"age": 40}), med.ADR_LABELS)


@pytest.mark.parametrize("field", [None, " ", 1])
def test_reject_ambiguous_feature_name(field):
    data = bundle(med.ADR_LABELS, med.ADR_LABELS, [0.7, 0.2, 0.1])
    data["feature_names"] = [field]
    with pytest.raises(med.MedicationEvidenceError):
        med._probabilities(data, pd.Series([40], index=[field]), med.ADR_LABELS)


@pytest.mark.parametrize(
    "classes,p",
    [
        (["major", "moderate", "none"], [0.1, 0.3, 0.6]),
        (med.DDI_LABELS, [0.2, 0.3, 0.4]),
        (med.DDI_LABELS, [0, 0, 0, float("nan")]),
        (med.DDI_LABELS, [0, 0, 0, 0.1]),
        (med.DDI_LABELS, [0, 0, -1, 2]),
    ],
)
def test_fail_closed(classes, p):
    with pytest.raises(med.MedicationEvidenceError):
        med._probabilities(
            bundle(classes, med.DDI_LABELS, p), pd.Series({"age": 40}), med.DDI_LABELS
        )


def test_api_withholds_incomplete_output(monkeypatch):
    from app import main

    def blocked(_):
        raise med.MedicationEvidenceError("private diagnostic")

    monkeypatch.setattr(main, "predict_medication_intelligence", blocked)
    monkeypatch.setattr(main, "_medication_assessment_response", lambda _: None)
    import inspect

    with pytest.raises(main.HTTPException) as exc:
        inspect.unwrap(main.medication_intelligence)(
            main.MedicationIntelligenceInput(medication_name="metformin")
        )
    assert exc.value.status_code == 503 and "withheld" in exc.value.detail
    assert "private diagnostic" not in exc.value.detail


@pytest.mark.parametrize(
    "classes,p",
    [
        (["low", "unknown", "high"], [0.1, 0.2, 0.7]),
        (["low", "high", "high"], [0.1, 0.2, 0.7]),
        (med.ADR_LABELS, [0.0, float("inf"), 0.0]),
        (med.ADR_LABELS, [[0.1, 0.2, 0.7]]),
    ],
)
def test_invalid_class_contract(classes, p):
    with pytest.raises(med.MedicationEvidenceError):
        med._probabilities(
            bundle(classes, med.ADR_LABELS, p), pd.Series({"age": 40}), med.ADR_LABELS
        )


def test_fitted_schema_and_input_validation():
    data = bundle(med.ADR_LABELS, med.ADR_LABELS, [0.1, 0.2, 0.7])
    for row in (pd.Series({"age": float("nan")}), pd.Series({"unknown": 4})):
        with pytest.raises(med.MedicationEvidenceError):
            med._probabilities(data, row, med.ADR_LABELS)
    data["model"].feature_names_in_ = ["wrong"]
    with pytest.raises(med.MedicationEvidenceError):
        med._probabilities(data, pd.Series({"age": 40}), med.ADR_LABELS)


@pytest.mark.parametrize("error", [FileNotFoundError, ValueError, EOFError])
def test_artifact_failure_is_withheld(monkeypatch, error):
    def missing(_):
        raise error("restricted path")

    monkeypatch.setattr(med, "load_verified_joblib", missing)
    with pytest.raises(med.MedicationEvidenceError, match="unavailable"):
        med.predict_medication_intelligence({})


def test_incomplete_interaction_abstains_before_other_loads(monkeypatch):
    calls = []

    def incomplete(path):
        calls.append(path)
        return bundle(["major", "moderate", "none"], med.DDI_LABELS, [0.1, 0.2, 0.7])

    monkeypatch.setattr(med, "load_verified_joblib", incomplete)
    with pytest.raises(med.MedicationEvidenceError):
        med.predict_medication_intelligence({})
    assert calls == [med.DDI_MODEL_PATH]

def test_intelligence_withholds_incomplete_bundle():
    from conftest import test_client as loopback_client
    from app.main import app

    with loopback_client(app) as client:
        response = client.post("/medications/intelligence", json={
            "medication_name": "metformin", "age": 40, "sex": "male"
        })
        assert response.status_code == 503
        assert "withheld" in response.text
        assert "combined_risk_score" not in response.text
