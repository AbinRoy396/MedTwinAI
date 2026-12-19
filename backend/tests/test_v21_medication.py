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
