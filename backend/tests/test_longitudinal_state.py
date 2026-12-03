from copy import deepcopy
from uuid import UUID

import pytest

from ai.diseases.feature_schemas import FEATURE_MODELS
from app.longitudinal_risk_inputs import prepare_risk_inputs
from app.longitudinal_state import StateInputError, build_longitudinal_state

PATIENT = "synthetic-longitudinal"


def identifier(number):
    return str(UUID(int=number))


def observation(number=1, code="glucose", value=95, unit="mg/dL", day="2025-04-01", **overrides):
    effective = {"precision": "day", "value": day} if day else None
    finding = {"value": value, "unit": unit, "effective": effective}
    return {
        "patient_id": PATIENT, "event_id": identifier(number), "receipt_id": identifier(number),
        "receipt_status": "committed", "publication_status": "published", "verification_status": "clinician_verified",
        "document_id": identifier(10000 + number), "candidate_id": identifier(20000 + number),
        "review_id": identifier(30000 + number), "run_id": identifier(40000 + number),
        "reviewer_id": "synthetic-reviewer", "published_at": "2025-07-01T15:00:00Z",
        "source_anchors": [{"page": 1, "anchor_id": identifier(50000 + number)}], "parser_version": "synthetic",
        "code": code, "finding": finding, "original": deepcopy(finding),
        "corrected": None, "event_revision": 1, "corrects_event_id": None,
        "correction_status": "root", "superseded_by": None, "quality_flags": [], **overrides,
    }


def build(*rows, eligible=None):
    return build_longitudinal_state(
        PATIENT, rows, eligible_event_ids=[row["event_id"] for row in rows] if eligible is None else eligible,
    )


def test_empty_and_single_verified_observation():
    empty = build()
    assert empty == build() and not empty.timeline and "glucose" in empty.missing_measurements
    state = build(observation())
    row, = state.active
    assert row.verification_status == "clinician_verified"
    assert row.measurement.effective.precision == "day" and row.measurement.value == 95
    assert row.receipt_id == row.event_id and row.anchors == ((1, identifier(50001)),)
    assert dict(state.latest)["glucose"] == row
    assert state.snapshot_id != empty.snapshot_id


def test_backdated_observation_and_exact_replay_preserve_latest_and_units():
    recent = observation(2, value=99, day="2025-06-01")
    old = observation(1, value=5, unit="mmol/L")
    state = build(recent, old, deepcopy(recent))
    assert state == build(old, recent)
    assert [row.event_id for row in state.timeline] == [old["event_id"], recent["event_id"]]
    assert dict(state.latest)["glucose"].measurement.value == 99
    assert {unit for _, unit, _ in state.series} == {"mg/dL", "mmol/L"}
    assert state == build({**old, "finding": {**old["finding"], "value": 5.0}}, recent)


@pytest.mark.parametrize("key", ["patient_id", "receipt_id", "review_id"])
def test_rejects_cross_patient_or_invalid_receipt_and_review_identity(key):
    row = observation()
    with pytest.raises(StateInputError):
        build({**row, key: "foreign-or-invalid"})


@pytest.mark.parametrize(("field", "value"), [
    ("receipt_status", "pending"), ("verification_status", "patient_reported"), ("publication_status", "proposed"),
])
def test_uncommitted_or_unverified_excluded(field, value):
    row = observation(**{field: value})
    assert not build(row, eligible=()).timeline
    with pytest.raises(StateInputError, match="incomplete_eligible_snapshot"):
        build(row)


def test_conflicting_replay_and_reused_review_rejected():
    original = observation()
    with pytest.raises(StateInputError, match="conflicting_clinical_identity"):
        build(original, observation(value=100))
    with pytest.raises(StateInputError, match="conflicting_clinical_identity"):
        build(original, observation(2, review_id=original["review_id"]))


def test_correction_preserves_original_and_only_tip_is_active():
    original = observation(superseded_by=identifier(2))
    corrected = observation(2, value=101, corrects_event_id=identifier(1), correction_status="linked", event_revision=2)
    corrected["original"] = {"value": None, "unit": "mg/dL", "effective": None}
    corrected["corrected"] = deepcopy(corrected["finding"])
    frozen_inputs = deepcopy((original, corrected))
    state = build(corrected, original, eligible=[identifier(2)])
    assert [row.measurement.value for row in state.timeline] == [95, 101]
    assert [row.event_id for row in state.active] == [identifier(2)]
    assert state.active[0].original.value is None and state.active[0].corrected.value == 101
    assert (original, corrected) == frozen_inputs
    assert state == build(original, corrected, eligible=[identifier(2)])


def test_unresolved_legacy_and_competing_corrections_never_become_active():
    root = observation(superseded_by=identifier(2))
    linked = observation(2, corrects_event_id=identifier(1), correction_status="linked", event_revision=2)
    fork = observation(3, corrects_event_id=identifier(1), correction_status="linked", event_revision=2)
    legacy = observation(4, code="creatinine", unit="mg/dL", correction_status="unresolved_legacy")
    state = build(root, linked, fork, legacy)
    assert not state.active and len(state.timeline) == 4
    assert "unresolved_correction" in state.timeline[-1].issues
    assert "unresolved_successor" in state.timeline[0].issues


@pytest.mark.parametrize(("fields", "issue"), [
    ({"day": None}, "missing_clinical_date"), ({"value": None}, "missing_value"),
    ({"unit": "unknown"}, "unsupported_unit"), ({"code": "weight", "unit": "kg"}, "unsupported_measurement"),
])
def test_unsupported_or_missing_measurements_are_retained(fields, issue):
    state = build(observation(**fields))
    assert not state.active and issue in state.unsupported[0].issues


@pytest.mark.parametrize(("value", "issue"), [(98, "conflicting_measurements"), (95, "duplicate_measurement")])
def test_same_time_values_without_specimen_identity_have_no_winner(value, issue):
    a, b = observation(1), observation(2, value=value)
    state = build(a, b)
    assert state == build(b, a)
    assert not state.active and all(issue in row.issues for row in state.timeline)


def test_older_active_value_is_not_used_as_latest_after_newer_withheld_value():
    prior = observation(1)
    later = observation(2, day="2025-06-01", unit="unknown")
    state = build(prior, later, eligible=[identifier(1)])
    assert len(state.active) == 1 and not state.latest
    assert state.withheld_latest == ("glucose",)


def test_mixed_precision_overlap_is_deferred_without_erasing_the_timestamp():
    dated = observation(1)
    timed = observation(2, finding={"value": 95, "unit": "mg/dL", "effective": {
        "precision": "instant", "value": "2025-04-01T14:30:00+05:30",
    }})
    state = build(timed, dated)
    assert not state.active and state == build(dated, timed)
    assert state.timeline[-1].measurement.effective.value == "2025-04-01T14:30:00+05:30"
    assert all("ambiguous_date_overlap" in row.issues for row in state.timeline)


def test_risk_inputs_use_actual_model_schema_and_reject_incompatible_units_and_context():
    state = build(
        observation(1, "sodium", 138, "mEq/L"),
        observation(2, "potassium", 4.1, "mmol/L"),
        observation(3, "glucose", 95, "mg/dL"),
        observation(4, "hemoglobin", 13.5, "g/dL"),
        observation(5, "creatinine", 1.2, "mg/dL"),
    )
    prepared = prepare_risk_inputs(state, "chronic-kidney-disease")
    assert not prepared.ready and "age" in prepared.missing_features
    assert {"bgr", "sc", "pot"} <= set(prepared.missing_features)
    assert prepared.incompatible_features == (("pot", "model_unit_mismatch"),)
    assert [(item.feature, item.event_id) for item in prepared.evidence] == [
        ("sod", identifier(1)), ("hemo", identifier(4)),
    ]
    for name, model in FEATURE_MODELS.items():
        if name != "chronic-kidney-disease":
            result = prepare_risk_inputs(state, name)
            assert not result.ready and not result.evidence
            assert result.missing_features == tuple(model.model_fields)


def test_model_integer_feature_rejects_fraction_without_rounding():
    state = build(observation(1, "sodium", 138.5, "mEq/L"))
    result = prepare_risk_inputs(state, "chronic-kidney-disease")
    assert result.incompatible_features == (("sod", "model_feature_out_of_contract"),)
    assert not result.evidence
