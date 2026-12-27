"""Reject ambiguous values and fitted output metadata in release adapters."""
from types import SimpleNamespace
import numpy as np
import pytest

from ai.diseases.models import PublicTabularModel, PneumoniaModel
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


def test_public_adapter_refuses_invalid_output_before_explanation():
    m = object.__new__(PublicTabularModel)
    m.model_name = "fixture"
    m.feature_names = ["x"]
    m.threshold = .5
    m.model = SimpleNamespace(classes_=[0, 1], predict_proba=lambda _: [[.1, .1]])
    with pytest.raises(ValueError, match="invalid_model_output"):
        m.predict({"x": 1.})


@pytest.mark.parametrize("pixels", [[256]*784, [np.nan]*784, ["128"]*784, [128]*783])
def test_bad_pneumonia_inputs(pixels):
    with pytest.raises(ValueError):
        PneumoniaModel._pixels({"pixels": pixels})
