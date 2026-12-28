from dataclasses import asdict
import pytest
from ai.diseases.models import HeartDiseaseModel, DiabetesModel, CKDModel, LiverDiseaseModel
from ai.lazy_disease import LazyDiseaseModel, ModelUnavailable
from app.main import CONDITION_BY_ID


@pytest.mark.parametrize("name,cls", [
    ("heart-disease", HeartDiseaseModel), ("diabetes", DiabetesModel),
    ("chronic-kidney-disease", CKDModel), ("liver-disease", LiverDiseaseModel),
])
def test_pinned_vector_batch_agrees_with_scalar(name, cls):
    model = LazyDiseaseModel.approved(cls, name)
    sample = CONDITION_BY_ID[name].example
    payloads = [sample, dict(sample, age=50), dict(sample, age=70)]
    scalar = [model.predict(row) for row in payloads]
    batched = model.predict_batch(payloads)
    for expected, actual in zip(scalar, batched, strict=True):
        a, b = asdict(expected), asdict(actual)
        ca, cb = a.pop("top_contributors"), b.pop("top_contributors")
        assert a == b
        assert [v["feature"] for v in ca] == [v["feature"] for v in cb]
        assert [v["value"] for v in ca] == pytest.approx([v["value"] for v in cb], abs=1e-10)
    for invalid in ([], [sample]*65, [sample, dict(sample, age=True)]):
        with pytest.raises(ModelUnavailable):
            model.predict_batch(invalid)
