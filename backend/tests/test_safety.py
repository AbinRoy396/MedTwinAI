import pytest
from pydantic import ValidationError
from app.medication_reference import _LABEL
from app.safety_chart import Chart
from app.safety_fixtures import SCENARIOS, fixture
from app.safety_rules import ingredient, resolve
from app.safety_rules import evaluate


def test_offline_reference():
    assert _LABEL.version == 103
    assert _LABEL.reviewed_at is None and "pending" in _LABEL.review_status
    assert _LABEL.formulation == "immediate-release tablet"
    assert "750 mg" not in _LABEL.strength
    assert _LABEL.source.endswith(str(_LABEL.drug_id))
    assert "2.4" in _LABEL.dose_reference
    assert "topiramate" in _LABEL.interaction_references[0]


@pytest.mark.parametrize("name", SCENARIOS)
def test_scenario(name):
    assert Chart.model_validate_json(fixture(name).model_dump_json()).synthetic


@pytest.mark.parametrize("change", [{"unit": "bad"}, {"measured": "2030-01-01"},
                                    {"value": float("nan")}, {"value": True}])
def test_bad_data(change):
    data = fixture("stable").model_dump()
    data["observations"][0].update(change)
    with pytest.raises(ValidationError):
        Chart.model_validate(data)


def test_resolution():
    course = fixture("stable").medications[0]
    assert ingredient("  Metformin   Hydrochloride ") == "metformin"
    assert ingredient("metformin plus") is None
    assert resolve(course) == str(_LABEL.drug_id)
    for key, value in [("strength", "750 mg"), ("formulation", "XR"), ("route", "IV")]:
        assert resolve(course.model_copy(update={key: value})) is None


def kinds(name):
    return {item.alert_type for item in evaluate(fixture(name))}


@pytest.mark.parametrize("scenario,expected", [
    ("duplicate", "duplicate_ingredient"), ("conflict", "conflicting_courses"),
    ("allergy", "allergy"), ("interaction", "interaction"),
    ("unknown", "coverage_gap"), ("liver", "hepatic_precaution"),
])
def test_rules(scenario, expected):
    assert expected in kinds(scenario)
    assert expected not in kinds("stable")


def test_inactive_interaction_and_contraindication():
    chart = fixture("interaction")
    chart.medications[-1].stopped = chart.medications[-1].started
    chart.conditions.append("diabetic ketoacidosis")
    results = {item.alert_type for item in evaluate(chart)}
    assert "interaction" not in results and "contraindication" in results


@pytest.mark.parametrize("onset,kind", [
    ("2026-04-01", "possible_event"), ("2025-10-01", "alternative_explanation"),
    ("2025-12-01", "insufficient_evidence"), (None, "insufficient_evidence")])
def test_symptom_timing(onset, kind):
    data = fixture("symptom").model_dump()
    data["symptoms"][0]["onset_day"] = onset
    assert kind in {f.alert_type for f in evaluate(Chart.model_validate(data))}
    assert "urgent_assessment" in kinds("urgent")


def test_unknown_start():
    chart = fixture("symptom")
    chart.medications[0].started = None
    assert "possible_event" not in {f.alert_type for f in evaluate(chart)}


@pytest.mark.parametrize("value,expected", [(29, "renal_contraindication"), (30, "renal_review"),
                                            (44, "renal_review"), (45, None)])
def test_renal_boundaries(value, expected):
    chart = fixture("declining")
    chart.observations[1].value = value
    assert [a.alert_type for a in evaluate(chart) if a.alert_type.startswith("renal_")] == (
        [expected] if expected else [])


def test_organ_gates():
    assert kinds("stable") == {"data_gap"}
    assert {"egfr_decline", "renal_review"} <= kinds("declining")
    for name in ("stable", "missing", "stale"):
        assert not {"egfr_decline", "renal_review"} & kinds(name)
    chart = fixture("declining")
    chart.observations.append(chart.observations[1])
    findings = {a.alert_type for a in evaluate(chart)}
    assert "conflicting_data" in findings and "renal_review" not in findings


def test_cardio_precaution_requires_recorded_acute_condition():
    chart = fixture("stable")
    chart.conditions.append("hypertension")
    assert "cardiovascular_precaution" not in {a.alert_type for a in evaluate(chart)}
    chart.conditions.append("acute congestive heart failure")
    alert = evaluate(chart)[0]
    assert alert.alert_type == "cardiovascular_precaution" and "5.1" in alert.evidence
