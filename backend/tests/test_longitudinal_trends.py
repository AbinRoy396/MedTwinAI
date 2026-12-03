from copy import deepcopy

import pytest

from ai.diseases.feature_schemas import FEATURE_MODELS
from app.longitudinal_risk_inputs import prepare_risk_inputs
from app.longitudinal_state import StateInputError
from app.longitudinal_trends import summarize_trends
from test_longitudinal_state import PATIENT, build, identifier, observation


def documented(number=1, *, specimen="plasma", timing="fasting", method="synthetic-assay", instant=None, **fields):
    row = observation(number, **fields)
    row["finding"]["context"] = {"specimen": specimen, "collection_timing": timing, "method": method}
    if instant is not None:
        row["finding"]["effective"] = {"precision": "instant", "value": instant}
    return row


def summarize(*rows, eligible=None):
    return summarize_trends(PATIENT, build(*rows, eligible=eligible))


def test_single_measurement_has_no_change():
    series, = summarize(documented()).series
    assert series.count == 1 and series.minimum == series.maximum == 95
    assert series.first == series.last and not series.trend_eligible
    assert series.absolute_change is None and "insufficient_observations" in series.limitations


@pytest.mark.parametrize(("last", "delta", "percent"), [(110, 10, 10), (90, -10, -10), (100, 0, 0)])
def test_numeric_change_preserves_context_and_has_no_clinical_interpretation(last, delta, percent):
    first = documented(1, value=100)
    last_row = documented(2, value=last, day="2025-07-01")
    original = deepcopy((first, last_row))
    summary = summarize(last_row, first, deepcopy(first))
    assert summary == summarize(first, last_row)
    series, = summary.series
    assert series.trend_eligible and series.absolute_change == delta and series.percentage_change == percent
    assert (series.minimum, series.maximum, series.count) == (min(100, last), max(100, last), 2)
    assert series.first.document_id == first["document_id"]
    assert series.elapsed_seconds is None and "imprecise_clinical_dates" in series.limitations
    assert (first, last_row) == original


def test_elapsed_seconds_only_for_exact_timestamps_retains_offsets():
    first = documented(1, instant="2025-04-01T13:00:00+05:30")
    last = documented(2, instant="2025-04-02T07:30:00Z")
    series, = summarize(last, first).series
    assert series.elapsed_seconds == 86400
    assert series.first.measurement.effective.value == "2025-04-01T13:00:00+05:30"
    mixed, = summarize(first, documented(2, day="2025-04-07")).series
    assert not mixed.trend_eligible and mixed.elapsed_seconds is None
    assert "mixed_clinical_date_precision" in mixed.limitations


@pytest.mark.parametrize("change", [
    {"specimen": "serum"}, {"timing": "random"}, {"method": "other-assay"}, {"unit": "mmol/L"},
])
def test_explicit_context_or_unit_difference_separates_series(change):
    first = documented(1)
    second = documented(2, day="2025-06-01", **change)
    summary = summarize(first, second)
    assert len(summary.series) == 2 and all(item.count == 1 and not item.trend_eligible for item in summary.series)
    issue = "incompatible_units_separated" if "unit" in change else "different_measurement_contexts_separated"
    assert all(issue in item.limitations for item in summary.series)


def test_different_known_specimens_can_coexist_at_the_same_time():
    state = build(documented(1), documented(2, specimen="serum", value=103))
    assert len(state.active) == 2 and "glucose" in state.withheld_latest
    assert len(summarize_trends(PATIENT, state).series) == 2


def test_unknown_context_cannot_establish_comparability():
    series, = summarize(observation(1), observation(2, day="2025-06-01")).series
    assert series.count == 2 and not series.trend_eligible
    assert series.minimum is None and series.absolute_change is None
    assert {"unknown_specimen", "unknown_collection_timing", "unknown_measurement_method"} <= set(series.limitations)
    explicit_unknown, = summarize(
        documented(1, specimen="n/a"), documented(2, specimen="n/a", day="2025-06-01"),
    ).series
    assert not explicit_unknown.trend_eligible and "unknown_specimen" in explicit_unknown.limitations


def test_zero_baseline_has_absolute_change_but_no_percentage():
    series, = summarize(documented(1, value=0), documented(2, value=10, day="2025-06-01")).series
    assert series.absolute_change == 10 and series.percentage_change is None
    assert "nonpositive_baseline_or_negative_endpoint" in series.limitations


def test_corrections_exclude_old_values_and_preserve_audit_references():
    prior = documented(1, superseded_by=identifier(2))
    correction = documented(2, value=105, corrects_event_id=identifier(1), correction_status="linked", event_revision=2)
    followup = documented(3, value=110, day="2025-06-01")
    summary = summarize(followup, correction, prior, eligible=(identifier(2), identifier(3)))
    series, = summary.series
    assert [row.event_id for row in series.observations] == [identifier(2), identifier(3)]
    assert series.absolute_change == 5
    assert [row.event_id for row in summary.correction_history] == [identifier(1), identifier(2)]
    assert summary.correction_history[0].measurement.value == 95


@pytest.mark.parametrize(("rows", "expected"), [
    (({"day": None},), "missing_clinical_date"),
    (({"code": "weight", "unit": "kg"},), "unsupported_measurement"),
    (({"correction_status": "unresolved_legacy"},), "unresolved_correction"),
    (({"value": 95}, {"value": 105}), "conflicting_measurements"),
])
def test_unusable_observations_report_why_no_trend_was_calculated(rows, expected):
    summary = summarize(*(documented(index, **fields) for index, fields in enumerate(rows, 1)))
    assert not summary.series
    assert summary.limitations == ("no_eligible_observations",)
    assert all(expected in row.issues for row in summary.withheld_observations)


def test_scope_and_snapshot_identity():
    state = build(documented())
    assert summarize_trends(PATIENT, state).source_snapshot_id == state.snapshot_id
    with pytest.raises(StateInputError, match="patient_scope_mismatch"):
        summarize_trends("another-patient", state)


def test_feature_readiness_reports_all_contracts_and_unverified_context():
    state = build(observation(1), observation(2, "creatinine", 1.1, "mg/dL"))
    for name, model in FEATURE_MODELS.items():
        result = prepare_risk_inputs(state, name)
        assert not result.ready
        assert [item.feature for item in result.feature_readiness] == list(model.model_fields)
    diabetes = {item.feature: item for item in prepare_risk_inputs(state, "diabetes").feature_readiness}
    assert diabetes["glucose"].timing_requirement == "two_hour_ogtt"
    assert diabetes["glucose"].specimen_requirement == "plasma"
    assert diabetes["glucose"].status == "incompatible"
    assert set(diabetes["glucose"].limitations) == {
        "model_collection_timing_unverified", "model_specimen_unverified",
    }
    ckd = {item.feature: item for item in prepare_risk_inputs(state, "chronic-kidney-disease").feature_readiness}
    assert ckd["sc"].specimen_requirement == "serum" and ckd["bgr"].timing_requirement == "random"
