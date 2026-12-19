"""Exposure registry must not mislabel reused test data as independent."""
from scripts.v170_dataset_exposure import build_registry
from backend.tests.test_v170_evidence_gate import fixtures


def test_scored_panels_are_never_untouched_confirmation():
    decisions, provenance = fixtures()
    result = build_registry(decisions, provenance)
    assert result["datasets"]
    assert all(d["previously_scored"] for d in result["datasets"])
    assert not any(d["untouched_confirmation_eligible"] for d in result["datasets"])
    observed = {model_id for d in result["datasets"] for model_id in d["model_ids"]}
    assert observed == {int(i) for i, row in decisions.items() if row["panels"]}


def test_unverified_patient_identity_is_explicit():
    decisions, provenance = fixtures()
    result = build_registry(decisions, provenance)
    for original in (2, 5, 8, 16, 22, 24):
        assert any(original in d["identity_limitations"] for d in result["datasets"])


def test_within_source_separation_alone_cannot_verify_identity():
    decisions, _ = fixtures()
    registry = build_registry(decisions, {})
    for dataset in registry["datasets"]:
        assert not dataset["patient_identity_verified_for_all"]
        assert dataset["identity_limitations"] == dataset["model_ids"]
