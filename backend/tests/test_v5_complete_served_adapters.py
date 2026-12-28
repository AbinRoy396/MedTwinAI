"""Synthetic regression fixtures for all remaining served model families."""
import pytest

from ai.diseases.models import PneumoniaModel, StrokeRiskModel, SepsisModel
from ai.lazy_disease import LazyDiseaseModel, ModelUnavailable
from app.main import CONDITION_BY_ID, app
from conftest import test_client as make_client


@pytest.mark.parametrize("name,cls", [
    ("pneumonia", PneumoniaModel), ("stroke-risk", StrokeRiskModel), ("sepsis", SepsisModel),
])
def test_remaining_batch_contracts(name, cls):
    model = LazyDiseaseModel.approved(cls, name)
    sample = {"pixels": [128]*784} if name == "pneumonia" else CONDITION_BY_ID[name].example
    rows = [sample, sample]
    assert model.predict_batch(rows) == [model.predict(row) for row in rows]
    for invalid in ([], rows*33, [sample, {}]):
        with pytest.raises(ModelUnavailable):
            model.predict_batch(invalid)


@pytest.mark.parametrize("name,kind", [("stroke-risk", "stroke_demo"), ("sepsis", "sepsis_demo")])
def test_synthetic_reference_explanation_is_explicit_and_repeatable(name, kind):
    client = make_client(app)
    inputs = CONDITION_BY_ID[name].example
    payload = {"model_type":kind, "instance_data":inputs}
    response = client.post("/explain", json=payload)
    assert response.status_code == 200
    result = response.json()
    assert result["model_id"] == name and result["synthetic_only"] and not result["diagnostic_approval"]
    assert result["score"] == result["reference_score"]
    assert set(result["feature_importance"]) == set(inputs)
    assert all(value == 0 for value in result["feature_importance"].values())
    changed = dict(payload, instance_data=dict(inputs, age=50))
    value=client.post("/explain", json=changed).json()
    assert value == client.post("/explain", json=changed).json()
    assert value["feature_importance"]["age"] == pytest.approx(value["score"]-result["score"])
    for invalid in (dict(payload, instance_data={}), dict(payload, method="shap"),
                    dict(payload, background_data=[[0]])):
        assert client.post("/explain", json=invalid).status_code == 422
