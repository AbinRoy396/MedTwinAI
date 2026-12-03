from copy import deepcopy
from importlib.metadata import PackageNotFoundError

import pytest

from ai.model_artifacts import ArtifactVerificationError
from app import disease_risk_readiness as readiness
from app import disease_risk_verification as verification
from app.longitudinal_state import StateInputError
from app.longitudinal_trends import summarize_trends
from test_longitudinal_state import PATIENT, build, identifier, observation


VECTORS = {
    "heart-disease": (60, 1, 2, 130, 230, 0, 1),
    "diabetes": (2, 128, 72, 23, 100, 28.0, 0.4, 45),
    "chronic-kidney-disease": (61, 80, 1.02, 1, 0, 1, 1, 0, 0, 120, 40, 1.3,
                               138, 4.2, 13.0, 40, 8000, 4.5, 1, 0, 0, 1, 0, 0),
    "liver-disease": (58, 1, 1.2, 0.4, 150, 30, 35, 6.5, 3.3, 1.0),
    "pneumonia": ([0, 128, 255, 128] * 196,),
    "stroke-risk": (60, 26.0, 135, 0, 0, 0, 1, 0, 0, 180),
    "sepsis": (60, 37.5, 85, 18, 9.0, 97, 85, 1.3, 0, 0),
}


def synthetic_input(model_id):
    contract = readiness.model_contract(model_id)
    return tuple(zip(contract.feature_order, VECTORS[model_id], strict=True))


@pytest.mark.parametrize("model_id", VECTORS)
def test_real_approved_artifacts_execute_only_in_synthetic_verification(model_id):
    contract = readiness.model_contract(model_id)
    empty = readiness.assess_model_readiness(PATIENT, build(), model_id)
    assert empty.status != readiness.ReadinessStatus.READY and empty.blocking_reasons
    assert empty.unsupported_features
    result = verification.verify_synthetic_inference(
        model_id, synthetic_input(model_id), expected_version=contract.version,
    )
    assert result.status == "verified"
    assert result.artifact_digest == empty.artifact_digest
    assert result.source == "synthetic_technical_fixture"


def reading(number=1, *, value=95, unit="mg/dL", when="2025-04-01T09:00:00Z", **context):
    row = observation(number, value=value, unit=unit)
    row["finding"]["effective"] = {"precision": "instant", "value": when}
    row["finding"]["context"] = {"specimen": "plasma", "collection_timing": "two_hour_ogtt",
                                 "method": "synthetic-lab-method", **context}
    row["original"] = deepcopy(row["finding"])
    return row


def assess(state, **kwargs):
    return readiness.assess_model_readiness(PATIENT, state, "diabetes", **kwargs)


@pytest.mark.parametrize(("row", "reason"), [
    (reading(unit="mmol/L"), "model_unit_mismatch"),
    (reading(specimen="unknown"), "model_specimen_unverified"),
    (reading(specimen="serum"), "model_specimen_unverified"),
    (reading(collection_timing=None), "model_collection_timing_unverified"),
    (reading(collection_timing="random"), "model_collection_timing_unverified"),
    (reading(method=None), "model_measurement_method_unverified"),
    (observation(), "collection_instant_unverified"),
    (reading(value=95.5), "model_feature_out_of_contract"),
])
def test_incompatible_clinical_evidence(row, reason):
    result = assess(build(row))
    feature = next(item for item in result.features if item.feature == "glucose")
    assert "glucose" in result.incompatible_features and reason in feature.reasons
    assert feature.evidence[0].event_id == row["event_id"]


def test_missing_and_unmapped_features_are_distinct():
    result = assess(build())
    assert result.missing_features == ("glucose",)
    assert "diabetes_pedigree" in result.unsupported_features
    assert not result.available_features


def test_correction_backdating_replay_and_trend_binding():
    original = reading()
    correction = reading(2, value=98)
    original["superseded_by"] = correction["event_id"]
    correction.update(event_revision=2, corrects_event_id=original["event_id"], correction_status="linked",
                      original=deepcopy(original["finding"]), corrected=deepcopy(correction["finding"]))
    old = reading(3, when="2025-03-01T09:00:00Z")
    state = build(original, correction, old, deepcopy(old))
    untouched = deepcopy(state)
    trend = summarize_trends(PATIENT, state)
    result = assess(state, trends=trend)
    assert result == assess(build(old, correction, original))
    assert state == untouched
    assert result.available_features == ("glucose",)
    feature = next(item for item in result.features if item.feature == "glucose")
    source, = feature.evidence
    assert (source.event_id, source.corrects_event_id) == (identifier(2), identifier(1))
    assert (source.original.value, source.corrected.value, source.measurement.value) == (95, 98, 98)
    assert result.status == readiness.ReadinessStatus.CONTRACT_UNRESOLVED
    with pytest.raises(StateInputError, match="scope_mismatch"):
        assess(state, trends=summarize_trends(PATIENT, build(old)))
    with pytest.raises(StateInputError, match="scope_mismatch"):
        readiness.assess_model_readiness("other", state, "diabetes")
    with pytest.raises(StateInputError, match="scope_mismatch"):
        build({**original, "patient_id": "other"})


@pytest.mark.parametrize(("value", "reason"), [(100, "conflicting_measurements"), (95, "duplicate_measurement")])
def test_parallel_evidence_never_falls_back_to_old_value(value, reason):
    result = assess(build(reading(), reading(2, value=value), reading(3, when="2025-03-01T09:00:00Z")))
    feature = next(item for item in result.features if item.feature == "glucose")
    assert feature.status == "incompatible" and reason in feature.reasons
    assert not result.available_features


@pytest.mark.parametrize(("error", "expected"), [
    (FileNotFoundError("private path"), "artifact_or_manifest_missing"),
    (ArtifactVerificationError("private path"), "artifact_integrity_unavailable"),
])
def test_unavailable_artifact_never_reaches_loader(monkeypatch, error, expected):
    def fail(*args):
        raise error

    monkeypatch.setattr(readiness, "verified_artifact", fail)
    monkeypatch.setattr(verification, "import_module", lambda *_: pytest.fail("loader invoked"))
    assert assess(build()).status == readiness.ReadinessStatus.ARTIFACT_UNAVAILABLE
    result = verification.verify_synthetic_inference("diabetes", synthetic_input("diabetes"), expected_version="3.0")
    assert result.status == expected and "private path" not in repr(result)


def test_invalid_order_width_types_and_release():
    features = synthetic_input("heart-disease")
    for vector, version, expected in (
        (features[::-1], "3.0", "incorrect_feature_order"),
        (features[:-1], "3.0", "incorrect_feature_order"),
        ((("age", True), *features[1:]), "3.0", "invalid_feature_values"),
        (features, "999", "unsupported_model_release"),
    ):
        assert verification.verify_synthetic_inference(
            "heart-disease", vector, expected_version=version,
        ).status == expected


def test_framework_and_dependency_failures(monkeypatch):
    def absent(*args):
        raise PackageNotFoundError("private path")

    for check, status in ((lambda *_: "0.0", "incompatible_framework_version"),
                          (absent, "inference_dependency_unavailable")):
        monkeypatch.setattr(verification, "version", check)
        assert verification.verify_synthetic_inference(
            "heart-disease", synthetic_input("heart-disease"), expected_version="3.0",
        ).status == status


def test_inference_failure_is_sanitized(monkeypatch):
    from ai.diseases.models import HeartDiseaseModel

    def fail(*args):
        raise RuntimeError("private patient value")

    monkeypatch.setattr(HeartDiseaseModel, "predict", fail)
    result = verification.verify_synthetic_inference(
        "heart-disease", synthetic_input("heart-disease"), expected_version="3.0",
    )
    assert result.status == "inference_failed" and "private patient value" not in repr(result)


@pytest.mark.parametrize(("field", "status"), [
    ("width", "artifact_feature_contract_mismatch"),
    ("output", "unexpected_inference_output"),
])
def test_unexpected_estimator_contract(monkeypatch, field, status):
    from types import SimpleNamespace

    from ai.diseases.models import HeartDiseaseModel

    if field == "width":
        original = HeartDiseaseModel._load_model

        def change_width(self):
            original(self)
            self.model = SimpleNamespace(n_features_in_=13)

        monkeypatch.setattr(HeartDiseaseModel, "_load_model", change_width)
    else:
        monkeypatch.setattr(HeartDiseaseModel, "predict", lambda *args: SimpleNamespace(
            prediction="Low Risk", confidence=101, decision_threshold=readiness.model_contract("heart-disease").threshold,
        ))
    assert verification.verify_synthetic_inference(
        "heart-disease", synthetic_input("heart-disease"), expected_version="3.0",
    ).status == status
