import json
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

import numpy as np

import pytest

from ai import served_contracts
from ai import model_artifacts
from ai.diseases.models import (CKDModel, DiabetesModel, HeartDiseaseModel, LiverDiseaseModel,
                                PneumoniaModel, SepsisModel, StrokeRiskModel)
from ai.lazy_disease import LazyDiseaseModel, ModelUnavailable
from app.main import CONDITION_BY_ID


ADAPTERS = {"chronic-kidney-disease": CKDModel, "diabetes": DiabetesModel,
            "heart-disease": HeartDiseaseModel, "liver-disease": LiverDiseaseModel,
            "pneumonia": PneumoniaModel, "sepsis": SepsisModel, "stroke-risk": StrokeRiskModel}


def test_artifact_bounded_read_rejects_growth_and_oversize(tmp_path, monkeypatch):
    from types import SimpleNamespace

    path = tmp_path / "synthetic.bin"
    path.write_bytes(b"abcd")
    digest = sha256(b"abcd").hexdigest()
    assert model_artifacts.verified_artifact(path, deployment_digest=digest).read() == b"abcd"
    with monkeypatch.context() as patch:
        patch.setattr(model_artifacts, "MAX_ARTIFACT_BYTES", 3)
        with pytest.raises(model_artifacts.ArtifactVerificationError):
            model_artifacts.verified_artifact(path, deployment_digest=digest)
    monkeypatch.setattr(model_artifacts, "fstat", lambda _: SimpleNamespace(st_size=3))
    with pytest.raises(model_artifacts.ArtifactVerificationError):
        model_artifacts.verified_artifact(path, deployment_digest=digest)


def test_all_original_rows_and_fixed_availability():
    rows = served_contracts.inventory()
    assert len({row["name"] for row in rows}) == 28
    assert len({row["sha256"] for row in rows}) == 28
    for row in rows:
        if row["id"] not in served_contracts.SERVED.values():
            assert row["operational_classification"] != "application-supported"
    for condition in ("ecg", "fusion", "medication", "tabular", "release:ckd_model.joblib"):
        with pytest.raises(ValueError):
            served_contracts.contract(condition)


@pytest.mark.parametrize("condition", ADAPTERS)
def test_fitted_contract_and_direct_input_rejection(condition):
    adapter = ADAPTERS[condition]()
    row = served_contracts.validate_adapter(condition, adapter)
    sample = {"pixels": [128]*784} if condition == "pneumonia" else dict(CONDITION_BY_ID[condition].example)
    expected = asdict(adapter.predict(sample))
    reference = expected.pop("top_contributors")
    for prediction in adapter.predict_batch([sample, sample]):
        actual = asdict(prediction)
        contributors = actual.pop("top_contributors")
        assert actual == expected
        assert [v["feature"] for v in contributors] == [v["feature"] for v in reference]
        assert [v["value"] for v in contributors] == pytest.approx([v["value"] for v in reference],abs=1e-10)
    if condition == "pneumonia":
        invalid = {"pixels": [True]+[128]*783}
        explanation = lambda data: adapter.explain_pixels(data["pixels"])
    else:
        invalid = dict(sample, **{adapter.feature_names[0]: True})
        explanation = lambda data: adapter.explain_reference(data, sample if row["threshold"] is None else None)
    for operation in (adapter.predict, explanation):
        with pytest.raises(ValueError):
            operation(invalid)
    if condition != "pneumonia":
        with pytest.raises(ValueError):
            explanation({})


def test_inventory_tampering_invalidates_loaded_model(tmp_path, monkeypatch):
    rows = served_contracts.inventory()
    path = tmp_path / "inventory.json"
    path.write_text(json.dumps(rows))
    monkeypatch.setattr(served_contracts, "INVENTORY", path)
    model = LazyDiseaseModel.approved(DiabetesModel, "diabetes")
    sample = CONDITION_BY_ID["diabetes"].example
    assert model.predict(sample)
    rows[4]["sha256"] = "0"*64
    path.write_text(json.dumps(rows))
    with pytest.raises(ModelUnavailable):
        model.predict(sample)
    assert model.availability() == "unavailable"
    path.write_text(Path(__file__).resolve().parents[2].joinpath("ai/evaluation/v5/model_registry.json").read_text())
    assert model.predict(sample)
    rows = served_contracts.inventory()
    rows[4]["threshold"] = .9
    path.write_text(json.dumps(rows))
    with pytest.raises(ModelUnavailable):
        model.predict(sample)
    assert model.availability() == "unavailable" or model.availability() == "checksum_verified"


def test_manifest_change_invalidates_content_cached_registry(tmp_path, monkeypatch):
    original = served_contracts.MANIFEST.read_bytes()
    manifest = tmp_path / "manifest.json"
    manifest.write_bytes(original)
    monkeypatch.setattr(served_contracts, "MANIFEST", manifest)
    model = LazyDiseaseModel.approved(HeartDiseaseModel, "heart-disease")
    sample = CONDITION_BY_ID["heart-disease"].example
    assert model.predict(sample)
    changed = json.loads(original)
    changed["heart_disease_benchmark.joblib"] = "0"*64
    manifest.write_text(json.dumps(changed))
    with pytest.raises(ModelUnavailable):
        model.predict(sample)
    manifest.write_bytes(original)
    assert model.predict(sample)


@pytest.mark.parametrize("condition", ADAPTERS)
def test_malformed_probability_and_class_order_fail_closed(condition, monkeypatch):
    adapter = ADAPTERS[condition]()
    sample = {"pixels": [128]*784} if condition == "pneumonia" else dict(CONDITION_BY_ID[condition].example)
    lazy = LazyDiseaseModel.approved(lambda: adapter, condition)
    assert lazy.predict(sample)
    explain = (lambda: lazy.explain_pixels(sample["pixels"])) if condition == "pneumonia" else (
        lambda: lazy.explain_reference(sample, sample if condition in {"sepsis", "stroke-risk"} else None))
    for invalid in (np.array([[np.nan, 0.]]), np.array([[.5,.6]]), np.array([[1.]])):
        with monkeypatch.context() as patch:
            patch.setattr(adapter.model,"predict_proba",lambda *_: invalid)
            if hasattr(adapter.model,"steps"):
                patch.setattr(adapter.model.steps[-1][1],"predict_proba",lambda *_: invalid)
            for operation in (lambda: lazy.predict(sample), lambda: lazy.predict_batch([sample]), explain):
                with pytest.raises(ModelUnavailable):
                    operation()
    with monkeypatch.context() as patch:
        estimator=adapter.model.steps[-1][1] if hasattr(adapter.model,"steps") else adapter.model
        patch.setattr(estimator,"classes_",np.array([1,0]))
        for operation in (lambda: lazy.predict(sample), explain):
            with pytest.raises(ModelUnavailable):
                operation()
