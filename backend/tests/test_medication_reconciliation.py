from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone

import pytest

from ai.digital_twin.models import DigitalTwinPatient, DigitalTwinTimeline, EventType, MedicationEvent
from app.longitudinal_state import ClinicalDate
from app.medication_evidence import document_medication_evidence, legacy_medication_evidence
from app.medication_reconciliation import (
    EvidenceKind as Kind, MedicationEvidence, MedicationProvenance, MedicationRegimen,
    MedicationStatus as Status, ReconciliationError, prepare_medication_safety, reconcile_medications,
)
from test_document_review import ReviewHarness

PATIENT = "synthetic-medication"
AS_OF = datetime(2026, 6, 1, tzinfo=timezone.utc)
START = ClinicalDate("instant", "2026-05-01T00:00:00Z")
END = ClinicalDate("instant", "2026-05-20T00:00:00Z")
REGIMEN = MedicationRegimen("500 mg", "500 mg", "oral", "daily", "tablet")


def evidence(identity="case-1", **fields):
    return MedicationEvidence(**{
        "patient_id": PATIENT, "kind": Kind.COURSE, "source_event_id": identity,
        "medication_name": "metformin", "provenance": MedicationProvenance("synthetic-chart", "clinician"),
        "recorded_at": START, "verification": "clinician_verified", "ingredient_id": "metformin",
        "regimen": REGIMEN, "start": START, "course_id": "course-1", **fields,
    })


def reconcile(*rows):
    return reconcile_medications(PATIENT, rows, as_of=AS_OF)


def test_single_confirmed_course_and_safety_preparation_never_assesses():
    course = evidence()
    view = reconcile(course)
    assert view.timeline[0].status is Status.ACTIVE
    result = prepare_medication_safety(view)
    assert result.confirmed == (("metformin", course.evidence_id),)
    assert "renal_context" in result.missing_context and not result.ready
    assert not hasattr(result, "interactions")


@pytest.mark.parametrize(("attribute", "value"), [
    ("formulation", "solution"), ("strength", "850 mg"), ("route", "subcutaneous"),
])
def test_different_regimens_and_courses_are_never_merged(attribute, value):
    first = evidence()
    second = evidence("case-2", course_id="course-2", regimen=replace(REGIMEN, **{attribute: value}))
    view = reconcile(first, second)
    assert len(view.timeline) == 2 and all(row.status is Status.ACTIVE for row in view.timeline)
    assert not prepare_medication_safety(view).confirmed
    assert {getattr(row.evidence.regimen, attribute) for row in view.timeline} == {
        getattr(REGIMEN, attribute), value,
    }


def test_duplicates_are_reported_and_replay_is_deterministic():
    row = evidence()
    second = evidence("case-2")
    view = reconcile(row, second, row)
    assert view == reconcile(second, row, row)
    assert len(view.timeline) == 2
    assert {item.code for item in view.discrepancies} == {"duplicate_evidence", "possible_duplicate_entries"}
    assert not prepare_medication_safety(view).confirmed


def test_conflicting_dose_frequency_and_status_are_withheld():
    first = evidence()
    second = evidence("case-2", regimen=replace(REGIMEN, dose="850 mg", frequency="twice daily"),
                      end=END, outcome="discontinued")
    view = reconcile(first, second)
    assert {item.code for item in view.discrepancies} == {"conflicting_course_status", "conflicting_course_details"}
    assert next(item.fields for item in view.discrepancies if item.fields) == ("dose", "frequency")
    assert all(row.status is Status.CONFLICT for row in view.timeline)
    assert not prepare_medication_safety(view).confirmed


def test_conflicting_explicit_course_dates_are_reported():
    view = reconcile(evidence(end=END), evidence("case-2", start=END,
                                              end=ClinicalDate("instant", "2026-05-24T00:00:00Z")))
    details = next(item for item in view.discrepancies if item.code == "conflicting_course_details")
    assert details.fields == ("end", "start")


@pytest.mark.parametrize(("kind", "status"), [
    (Kind.PRESCRIPTION, Status.UNKNOWN), (Kind.REPORTED_USE, Status.REPORTED),
    (Kind.DISPENSING, Status.UNKNOWN), (Kind.MENTION, Status.HISTORICAL), (Kind.EXTRACTION, Status.EXTRACTION),
])
def test_distinct_evidence_types_are_not_confirmed_use(kind, status):
    row = evidence(kind=kind, verification="unverified" if kind is Kind.EXTRACTION else "clinician_verified")
    view = reconcile(row)
    assert view.timeline[0].status is status
    assert not prepare_medication_safety(view).confirmed


def test_prescription_report_difference_is_a_discrepancy_not_an_error():
    view = reconcile(evidence(kind=Kind.PRESCRIPTION), evidence("case-2", kind=Kind.REPORTED_USE,
                                                               regimen=replace(REGIMEN, dose="850 mg")))
    difference, = view.discrepancies
    assert difference.code == "prescription_reported_use_difference" and difference.fields == ("dose",)


def test_missing_identity_strength_route_and_dates_are_explicit():
    view = reconcile(evidence(ingredient_id=None, regimen=MedicationRegimen(dose="recorded dose"), start=None))
    assert view.timeline[0].status is Status.UNKNOWN
    assert {"ingredient", "strength", "route", "frequency", "start"} <= set(view.timeline[0].missing)


@pytest.mark.parametrize(("outcome", "status"), [
    ("completed", Status.COMPLETED), ("discontinued", Status.DISCONTINUED), (None, Status.UNKNOWN),
])
def test_ended_courses_require_explicit_completion_or_discontinuation(outcome, status):
    view = reconcile(evidence(end=END, outcome=outcome))
    assert view.timeline[0].status is status and not prepare_medication_safety(view).confirmed


def test_exact_end_boundary_and_ambiguous_day_boundary():
    timestamp = ClinicalDate("instant", AS_OF.isoformat())
    assert reconcile(evidence(end=timestamp, outcome="discontinued")).timeline[0].status is Status.DISCONTINUED
    day = ClinicalDate("day", AS_OF.date().isoformat())
    assert reconcile(evidence(end=day, outcome="discontinued")).timeline[0].status is Status.UNKNOWN


def test_backdated_correction_keeps_prior_regimen_without_mutation():
    original = evidence()
    correction = evidence("case-2", corrects_evidence_id=original.evidence_id,
                          regimen=replace(REGIMEN, dose="850 mg"), start=ClinicalDate("day", "2026-04-01"),
                          recorded_at=END)
    view = reconcile(correction, original)
    assert view == reconcile(original, correction)
    assert view.timeline[0].superseded_by == correction.evidence_id
    assert original.regimen.dose == "500 mg" and correction.start.precision == "day"
    assert prepare_medication_safety(view).confirmed == (("metformin", correction.evidence_id),)


def test_forked_corrections_and_scope_mismatch_fail_closed():
    original = evidence()
    one = evidence("case-2", corrects_evidence_id=original.evidence_id)
    two = evidence("case-3", corrects_evidence_id=original.evidence_id)
    view = reconcile(original, one, two)
    assert all(row.status is Status.CONFLICT for row in view.timeline)
    with pytest.raises(ReconciliationError, match="patient_scope_mismatch"):
        reconcile(original, evidence(patient_id="other-patient"))
    with pytest.raises(ReconciliationError, match="conflicting_evidence_identity"):
        reconcile(original, evidence(medication_name="lisinopril"))


def test_legacy_chart_is_not_changed_or_promoted():
    timeline = DigitalTwinTimeline(DigitalTwinPatient(PATIENT, "Synthetic"))
    timeline.patient.current_medications.append(MedicationEvent(
        "metformin", "500 mg", "oral", "daily", EventType.MEDICATION_START,
        started_at=datetime(2026, 5, 1, tzinfo=timezone.utc), notes="private synthetic note",
    ))
    before = deepcopy(timeline)
    view = reconcile(*legacy_medication_evidence(timeline))
    row, = view.timeline
    assert row.status is Status.UNKNOWN and row.evidence.course_id is None
    assert "private synthetic note" not in repr(view)
    assert timeline == before


def test_document_candidate_review_never_establishes_medication_use():
    harness = ReviewHarness("Rx: metformin; route: oral", "prescription")
    unverified = document_medication_evidence(harness.entry, AS_OF)
    assert reconcile_medications(unverified.patient_id, [unverified], as_of=AS_OF).timeline[0].status is Status.EXTRACTION
    reviewed = harness.submit()
    row = document_medication_evidence(harness.entry, AS_OF, reviewed)
    assert row.kind is Kind.EXTRACTION and row.verification == "clinician_verified"
    assert row.provenance.review_id == str(reviewed.review_id)
    assert row.source_context == "documented_prescription" and row.regimen.dose is None
    assert "Rx: metformin" not in repr(row)
