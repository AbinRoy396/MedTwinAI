from copy import deepcopy
from dataclasses import replace

import pytest

from app.clinical_evidence import _BoundSafetyContext, _CapturedEvidence, _summarize
from app.disease_risk_readiness import ReadinessStatus
from app.longitudinal_state import StateInputError, build_longitudinal_state
from app.medication_reconciliation import EvidenceKind, MedicationStatus, ReconciliationError
from app.reconciled_medication_safety import AllergyEvidence, SafetyContext
from test_longitudinal_state import identifier, observation
from test_longitudinal_trends import documented
from test_medication_reconciliation import AS_OF, PATIENT, REGIMEN, evidence, reconcile
from test_reconciled_medication_safety import course, fact, renal


def capture(*observations, medications=()):
    placed = [{**row, "patient_id": PATIENT} for row in observations]
    state = build_longitudinal_state(PATIENT, placed, eligible_event_ids=[row["event_id"] for row in placed])
    return _CapturedEvidence(PATIENT, AS_OF, state, medications)


def test_summary_unifies_verified_facts_descriptive_trends_rules_and_readiness(monkeypatch):
    from app import disease_risk_verification

    monkeypatch.setattr(disease_risk_verification, "verify_synthetic_inference",
                        lambda *args: pytest.fail("summary invoked inference"))
    meds = (course("m", "metformin"), course("a", "amoxicillin"),
            evidence("reported", kind=EvidenceKind.REPORTED_USE, verification="patient_reported"),
            evidence("candidate", kind=EvidenceKind.EXTRACTION, verification="unverified"),
            evidence("historical", kind=EvidenceKind.MENTION))
    first, second = documented(1), documented(2, value=120, day="2025-06-01")
    snapshot = capture(first, second, medications=meds)
    preserved = deepcopy(snapshot)
    allergy = AllergyEvidence(fact("allergy"), "amoxicillin")
    context = SafetyContext(PATIENT, reconcile(*meds).snapshot_id, allergies=(allergy,), renal=(renal(),))
    bound = _BoundSafetyContext(snapshot.state.snapshot_id, context)
    summary = _summarize(snapshot, safety_context=bound)
    assert summary.generated_at == AS_OF and snapshot == preserved
    assert summary == _summarize(capture(second, first, medications=meds[::-1]), safety_context=bound)
    assert summary.descriptive_trends.series[0].absolute_change == 25
    assert summary.measurement_timeline[0].anchors == ((1, identifier(50001)),)
    assert summary.latest_observations[0][1].measurement.effective.precision == "day"
    statuses = {item.status for item in summary.medication_reconciliation.timeline}
    assert {MedicationStatus.ACTIVE, MedicationStatus.EXTRACTION, MedicationStatus.REPORTED,
            MedicationStatus.HISTORICAL} <= statuses
    safety = summary.medication_safety
    findings = [f for check in safety.checks for f in check.findings]
    assert any("allergy" in f.supporting_evidence_ids for f in findings)
    assert any("renal" in f.supporting_evidence_ids and f.severity for f in findings)
    assert all(f.clinician_review_required and not hasattr(f, "recommendation") for f in findings)
    assert {item.source.evidence_id for item in safety.supporting_facts} == {"allergy", "renal"}
    assert "hepatic_context_not_integrated" in safety.missing_context
    assert len(summary.model_readiness) == 7
    heart = next(model for model in summary.model_readiness if model.contract.model_id == "heart-disease")
    assert heart.status == ReadinessStatus.CONTRACT_UNRESOLVED
    assert "public_schema_artifact_mismatch" in heart.blocking_reasons
    assert not any(item.status is ReadinessStatus.READY for item in summary.model_readiness)


def test_empty_snapshot_reports_missing_knowledge_without_negative_assessment():
    summary = _summarize(capture())
    assert not summary.measurement_timeline and not summary.medication_reconciliation.timeline
    assert summary.descriptive_trends.limitations == ("no_eligible_observations",)
    assert {"verified_allergy_history", "verified_renal_context"} <= set(summary.medication_safety.missing_context)
    assert all(check.status == "not_performed" for check in summary.medication_safety.checks)
    assert "does not establish medication safety" in summary.medication_safety.limitation


def test_corrections_conflicts_and_measurement_gaps_remain_separate():
    first = observation(1, superseded_by=identifier(2))
    correction = observation(2, value=99, corrects_event_id=identifier(1), correction_status="linked", event_revision=2)
    conflicting = observation(3, value=100)
    unit = observation(4, "potassium", 4.1, "incompatible")
    undated = observation(5, "sodium", 138, "mEq/L", day=None)
    summary = _summarize(capture(first, correction, conflicting, unit, undated))
    assert [o.event_id for o in summary.correction_history] == [identifier(1), identifier(2)]
    assert identifier(1) not in {o.event_id for o in summary.eligible_observations}
    assert any("conflicting_measurements" in issue.details for issue in summary.conflicting_evidence)
    assert any("unsupported_unit" in issue.details for issue in summary.unsupported_evidence)
    assert any("missing_clinical_date" in issue.details for issue in summary.missing_information)
    assert "glucose" not in dict(summary.latest_observations)


def test_unknown_medication_identity_and_discrepancies_do_not_turn_into_warnings():
    unknown = evidence("unknown", course_id=None)
    unsupported = course("unsupported", "unsupported drug")
    rx = evidence("rx", kind=EvidenceKind.PRESCRIPTION, course_id=None, regimen=REGIMEN)
    use = evidence("use", kind=EvidenceKind.REPORTED_USE, course_id=None,
                   regimen=replace(REGIMEN, dose="different documented dose"))
    summary = _summarize(capture(observation(), medications=(rx, use, unknown, unsupported)))
    assert any(item.code == "prescription_reported_use_difference" for item in summary.conflicting_evidence)
    assert any(item.code == "unsupported_identity" for item in summary.unsupported_evidence)
    assert any(item.code == "unknown_status" for item in summary.unsupported_evidence)
    assert not any(check.findings for check in summary.medication_safety.checks)
    assert "unknown_specimen" in summary.descriptive_trends.series[0].limitations
    diabetes = next(model for model in summary.model_readiness if model.contract.model_id == "diabetes")
    assert "glucose" in diabetes.incompatible_features and "age" in diabetes.unsupported_features


def test_scope_and_safety_snapshot_mismatch_fail_closed():
    current = capture(observation(), medications=(evidence(),))
    with pytest.raises(StateInputError, match="patient_scope_mismatch"):
        _summarize(replace(current, patient_id="other"))
    with pytest.raises(ReconciliationError, match="patient_scope_mismatch"):
        _summarize(replace(current, medications=(replace(evidence(), patient_id="other"),)))
    context = SafetyContext(PATIENT, reconcile(evidence()).snapshot_id)
    with pytest.raises(StateInputError, match="safety_clinical_snapshot_mismatch"):
        _summarize(current, safety_context=_BoundSafetyContext(capture().state.snapshot_id, context))
    with pytest.raises(ReconciliationError, match="safety_snapshot_mismatch"):
        _summarize(current, safety_context=_BoundSafetyContext(
            current.state.snapshot_id, replace(context, snapshot_id=reconcile().snapshot_id),
        ))
