import numpy as np
import pytest
from sklearn.linear_model import LogisticRegression
from ai.pixel_attribution import decompose, explain_image
from ai.diseases.models import PneumoniaModel


def test_synthetic_exact_reconstruction_and_reference_change():
    x = np.zeros((4, 784))
    x[1:, 3] = [0.25, 0.75, 1.]
    model = LogisticRegression().fit(x, [0, 0, 1, 1])
    maps, base, err = decompose(model, x, x[:1])
    assert maps.shape == (4, 28, 28) and err < 1e-9
    np.testing.assert_allclose(maps.sum((1, 2))+base, model.decision_function(x))
    changed, _, _ = decompose(model, x, x[-1:])
    assert not np.array_equal(maps, changed)
    for bad in (np.full((1, 784), np.nan), np.ones((1, 784))*2, np.ones((1, 3))):
        with pytest.raises(ValueError):
            decompose(model, bad, x[:1])


def test_pinned_public_image_synthetic_explanation():
    model = PneumoniaModel()
    receipt = explain_image(model, [128]*784)
    assert receipt["model_id"] == 16 and receipt["research_only"] is True
    assert receipt["reconstruction_error"] < 1e-9
    for bad in ([True]*784, [256]*784, [128]*783):
        with pytest.raises(ValueError):
            explain_image(model, bad)


def test_public_benchmark_explanation_endpoint():
    from app.main import app
    from conftest import test_client
    client = test_client(app)
    payload = {"model_type": "pneumonia_benchmark", "instance_data": {"pixels": [128]*784}}
    result = client.post("/explain", json=payload)
    assert result.status_code == 200
    assert result.json()["research_only"] is True and result.json()["model_id"] == 16
    assert result.json()["reconstruction_error"] < 1e-9
    for bad in ([True]*784, [256]*784, [128]*783):
        assert client.post("/explain", json=dict(payload, instance_data={"pixels": bad})).status_code == 422
    assert client.post("/explain", json=dict(payload, method="shap")).status_code == 422
