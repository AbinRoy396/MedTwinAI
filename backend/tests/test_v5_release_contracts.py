"""Reject ambiguous values and fitted output metadata in release adapters."""
import numpy as np
import pytest

from ai.diseases.models import PneumoniaModel
from ai.research_binary_contract import binary_score, checked_threshold


@pytest.mark.parametrize("scores", [
    [[.1, .1]], [[-.1, 1.1]], [[np.nan, .3]], [[True, False]],
    [[.5, .5], [.5, .5]], ["0.7", "0.3"],
])
def test_invalid_probability_vector(scores):
    with pytest.raises(ValueError):
        binary_score(scores)


@pytest.mark.parametrize("labels,threshold", [
    ([1, 0], .5), ([0, 1], "0.5"), ([0, 1], np.nan), ([0, 1], True),
])
def test_invalid_fitted_contract(labels, threshold):
    with pytest.raises(ValueError):
        checked_threshold(labels, threshold)


def test_public_adapter_refuses_invalid_output_before_explanation(monkeypatch):
    from ai.diseases.models import HeartDiseaseModel
    from app.main import CONDITION_BY_ID

    m = HeartDiseaseModel()
    estimator = m.model[-1]
    monkeypatch.setattr(estimator, "predict_proba", lambda _: [[.1, .1]])
    monkeypatch.setattr(estimator, "decision_function", lambda _: pytest.fail("Explanation ran after invalid scores"))
    with pytest.raises(ValueError, match="invalid_model_output"):
        m.predict(CONDITION_BY_ID["heart-disease"].example)


@pytest.mark.parametrize("pixels", [[256]*784, [np.nan]*784, ["128"]*784, [128]*783])
def test_bad_pneumonia_inputs(pixels):
    with pytest.raises(ValueError):
        PneumoniaModel._pixels({"pixels": pixels})


def test_prediction_route_rejects_duplicate_and_coerced_fields():
    import json
    from app.main import app
    from conftest import test_client
    client = test_client(app)
    payload = dict(pregnancies=2, glucose=100, blood_pressure=75,
                   skin_thickness=20, insulin=80, bmi=26, diabetes_pedigree=.4, age=47)
    url = "/predict/diabetes"
    assert client.post(url, json=payload).status_code == 200
    for bad in (True, "47", 47.5):
        assert client.post(url, json=dict(payload, age=bad)).status_code == 422
    raw = json.dumps(payload)[:-1] + ', "age": 48}'
    assert client.post(url, content=raw, headers={"Content-Type": "application/json"}).status_code == 422
    assert client.post("/explain", content='{"model_type":"tabular","instance_data":{"age":NaN}}',
                       headers={"Content-Type": "application/json"}).status_code == 422


def test_every_served_numeric_field_rejects_malformed_payloads():
    from app.main import CONDITION_BY_ID
    from ai.diseases.feature_schemas import FEATURE_MODELS
    from pydantic import ValidationError
    for condition, schema in FEATURE_MODELS.items():
        sample = {"pixels": [128]*784} if condition == "pneumonia" else {
            k: CONDITION_BY_ID[condition].example[k] for k in schema.model_fields
        }
        schema.model_validate(sample)
        for field in schema.model_fields:
            for invalid in (True, False, None, "1", np.nan, np.inf, {}, []):
                with pytest.raises(ValidationError):
                    schema.model_validate(dict(sample, **{field: invalid}))
            with pytest.raises(ValidationError):
                schema.model_validate({k: v for k, v in sample.items() if k != field})
        with pytest.raises(ValidationError):
            schema.model_validate(dict(sample, unrecognized=1))
