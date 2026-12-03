from copy import deepcopy
from dataclasses import replace

import pytest

from app.longitudinal_state import ClinicalDate
from app.medication_reconciliation import EvidenceKind, ReconciliationError
from app.reconciled_medication_safety import (
    AllergyEvidence, ConditionEvidence, FactSource, RenalEvidence, SafetyContext, evaluate_reconciled_safety,
)
from test_medication_reconciliation import AS_OF, END, PATIENT, REGIMEN, START, evidence, reconcile


def course(source, name, **kwargs):
    return evidence(source, medication_name=name, ingredient_id=name, course_id=source, **kwargs)


def fact(identity, **kwargs):
    return FactSource(**{
        "patient_id": PATIENT, "evidence_id": identity, "recorded_at": END,
        "verification": "clinician_verified", **kwargs,
    })


def renal(**kwargs):
    return RenalEvidence(**{
        "source": fact("renal"), "code": "egfr", "value": 25, "unit": "mL/min/1.73m²",
        "effective": END, "specimen": "serum", **kwargs,
    })


def evaluate(*exposure_rows, **facts):
    view = reconcile(*exposure_rows)
    return evaluate_reconciled_safety(PATIENT, view, SafetyContext(PATIENT, view.snapshot_id, **facts))


def checks(report, category):
    return [check for check in report.checks if check.category == category]


def test_confirmed_course_only_runs_available_checks_without_recommending_treatment():
    report = evaluate(evidence())
    assert report.exposures[0].eligibility == "eligible"
    assert checks(report, "drug_interaction")[0].status == "not_performed"
    assert checks(report, "renal_context")[0].limitations == ("verified_egfr_missing",)
    assert "does not establish medication safety" in report.limitation
    assert not hasattr(report, "recommendation")


@pytest.mark.parametrize(("fields", "reason"), [
    ({"kind": EvidenceKind.EXTRACTION, "verification": "unverified"}, "confirmed_current_course_missing"),
    ({"kind": EvidenceKind.PRESCRIPTION}, "confirmed_current_course_missing"),
    ({"kind": EvidenceKind.REPORTED_USE}, "confirmed_current_course_missing"),
    ({"course_id": None}, "confirmed_current_course_missing"),
    ({"outcome": "discontinued", "end": END}, "course_not_current"),
    ({"ingredient_id": "unsupported"}, "unsupported_or_inconsistent_identity"),
    ({"ingredient_id": "lisinopril"}, "unsupported_or_inconsistent_identity"),
    ({"regimen": replace(REGIMEN, route=None, strength="unknown")}, "missing_route"),
])
def test_unsupported_exposure_is_never_used_to_check_interactions(fields, reason):
    row = evidence(**fields)
    report = evaluate(row)
    assert report.exposures[0].eligibility != "eligible"
    assert reason in report.exposures[0].reasons
    assert not any(check.findings for check in report.checks)


def test_existing_interaction_rule_deduplicates_replays_and_preserves_severity():
    a, b = course("a", "warfarin"), course("b", "amoxicillin")
    report = evaluate(a, b, a)
    check, = checks(report, "drug_interaction")
    finding, = check.findings
    assert check.status == "evaluated" and finding.clinician_review_required
    assert set(finding.ingredients) == {"warfarin", "amoxicillin"}
    assert set(finding.evidence_ids) == {a.evidence_id, b.evidence_id}
    assert finding.severity is not None and "drug_interaction" in finding.rule_id
    assert report == evaluate(b, a, a)


def test_corrected_evidence_rebuilds_interactions_without_mutation():
    original = course("a", "warfarin")
    new = replace(original, source_event_id="a-corrected", recorded_at=END,
                  corrects_evidence_id=original.evidence_id, regimen=replace(REGIMEN, dose="documented revision"))
    other = course("b", "amoxicillin")
    rows = (original, new, other)
    original_rows = deepcopy(rows)
    report = evaluate(*rows)
    result, = checks(report, "drug_interaction")
    assert new.evidence_id in result.findings[0].evidence_ids
    assert original.evidence_id not in result.findings[0].evidence_ids
    assert next(item for item in report.exposures if item.evidence_id == original.evidence_id).reasons == ("superseded",)
    assert original_rows == rows


@pytest.mark.parametrize("change", [
    {"regimen": replace(REGIMEN, dose="different dose")},
    {"end": END, "outcome": "discontinued"},
])
def test_conflicting_course_evidence_blocks_definitive_evaluation(change):
    first = course("a", "warfarin")
    second = replace(first, source_event_id="conflict", **change)
    report = evaluate(first, second, course("b", "amoxicillin"))
    assert checks(report, "drug_interaction")[0].status == "not_performed"
    assert all(row.eligibility == "conflicting_evidence" for row in report.exposures if row.ingredient == "warfarin")


def test_verified_allergy_and_condition_checks_use_existing_rules():
    record = course("antibiotic", "amoxicillin")
    allergy = AllergyEvidence(fact("allergy"), "amoxicillin")
    condition = ConditionEvidence(fact("condition"), "penicillin allergy")
    report = evaluate(record, allergies=(allergy,), conditions=(condition,))
    allergy_finding, = checks(report, "recorded_allergy")[0].findings
    assert allergy_finding.severity is None and "allergy" in allergy_finding.evidence_ids
    condition_finding, = checks(report, "documented_condition")[0].findings
    assert "condition" in condition_finding.evidence_ids and condition_finding.severity
    unverified = replace(allergy, source=replace(allergy.source, verification="patient_reported"))
    assert checks(evaluate(record, allergies=(unverified,)), "recorded_allergy")[0].status == "insufficient_evidence"


@pytest.mark.parametrize(("fields", "reason"), [
    ({"unit": "mg/dL"}, "incompatible_egfr_unit"),
    ({"specimen": None}, "verified_egfr_specimen_missing_or_incompatible"),
    ({"effective": ClinicalDate("day", "2026-05-20")}, "egfr_date_or_verification_invalid"),
    ({"effective": ClinicalDate("instant", "2026-03-01T01:00:00Z")}, "egfr_stale"),
])
def test_incompatible_laboratory_evidence_does_not_run_renal_rule(fields, reason):
    result, = checks(evaluate(evidence(), renal=(renal(**fields),)), "renal_context")
    assert result.status == "insufficient_evidence" and reason in result.limitations and not result.findings


def test_renal_rule_retains_clinical_provenance_and_reports_existing_conflict():
    result, = checks(evaluate(evidence(), renal=(renal(),)), "renal_context")
    assert result.status == "evaluated"
    finding, = result.findings
    assert finding.severity == "high" and "renal" in finding.evidence_ids
    other = renal(source=fact("renal-other"), value=75)
    conflicting, = checks(evaluate(evidence(), renal=(renal(), other)), "renal_context")
    assert conflicting.status == "conflicting_evidence" and not conflicting.findings


def test_mixed_patient_or_stale_snapshot_fails_closed():
    view = reconcile(evidence())
    with pytest.raises(ReconciliationError, match="patient_scope_mismatch"):
        evaluate_reconciled_safety(PATIENT, view, SafetyContext(PATIENT, view.snapshot_id,
                                   renal=(renal(source=fact("foreign", patient_id="other")),)))
    with pytest.raises(ReconciliationError, match="safety_snapshot_mismatch"):
        evaluate_reconciled_safety(PATIENT, view, SafetyContext(PATIENT, "old-snapshot"))
