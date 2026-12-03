from copy import deepcopy
from dataclasses import replace

import pytest
from pydantic import ValidationError

from app.clinical_evidence import _BoundSafetyContext, _summarize
from app.disease_risk_readiness import ReadinessStatus
from app.document_lifecycle import DocumentServiceError
from app.medication_reconciliation import EvidenceKind, MedicationStatus
from app.reconciled_medication_safety import AllergyEvidence, SafetyContext
from app.treatment_option_comparison import (
    ComparisonRequest, ProposedMedication, TreatmentOption, _compare,
)
from test_clinical_evidence import capture
from test_longitudinal_state import identifier, observation
from test_medication_reconciliation import END, PATIENT, evidence, reconcile
from test_reconciled_medication_safety import course, fact


def option(option_id="med", name="metformin", **fields):
    return TreatmentOption(option_id=option_id, display_name="Clinician option", kind="medication",
                           medication=ProposedMedication(name=name), **fields)


def other(option_id="other", **fields):
    return TreatmentOption(option_id=option_id, display_name="Clinician alternative", kind="other", **fields)


def request(*options):
    return ComparisonRequest(options=options)


def test_clinician_input_order_and_replay_no_ranking_or_inference(monkeypatch):
    from app import disease_risk_verification

    monkeypatch.setattr(disease_risk_verification, "verify_synthetic_inference",
                        lambda *args: pytest.fail("comparison ran prediction"))
    summary = _summarize(capture())
    original = deepcopy(summary)
    inputs = request(other("z", rationale="Synthetic effectiveness claim", supplied_references=("external-1",)),
                     option("a"), other("m", treatment_details="Clinician supplied detail"))
    result = _compare(PATIENT, inputs, summary)
    assert len(request(option(), other()).options) == 2
    assert [item.clinician_supplied.option_id for item in result.options] == ["z", "a", "m"]
    assert result == _compare(PATIENT, inputs, summary) and summary == original
    assert result.comparison_id != _compare(PATIENT, request(*reversed(inputs.options)), summary).comparison_id
    assert "clinician_rationale_and_supplied_references_not_adjudicated" in result.options[0].unsupported_claims
    assert result.options[0].source_references == ()
    assert len(result.model_readiness) == 7
    assert not any(item.status is ReadinessStatus.READY for item in result.model_readiness)
    assert any("public_schema_artifact_mismatch" in model.blocking_reasons for model in result.model_readiness)
    assert not any(hasattr(result, field) for field in ("ranking", "recommendation", "selected_option", "treatment_score"))


@pytest.mark.parametrize("invalid", [
    lambda: request(option(), option()),
    lambda: request(option()),
    lambda: TreatmentOption(option_id="id", display_name="Name", kind="medication"),
    lambda: TreatmentOption(option_id="id", display_name="Name", kind="other", medication=ProposedMedication(name="x")),
    lambda: ProposedMedication(name="metformin; warfarin"),
    lambda: ProposedMedication(name=""),
    lambda: ProposedMedication(name="metformin", dose=123),
    lambda: option(observation_ids=(identifier(1), identifier(1))),
    lambda: option(observation_ids=("not-a-valid-source",)),
])
def test_invalid_inputs_rejected(invalid):
    with pytest.raises(ValidationError):
        invalid()


def test_unknown_treatment_missing_details_and_combination_boundaries():
    summary = _summarize(capture(medications=(course("a", "amoxicillin"),)))
    result = _compare(PATIENT, request(other(), option("unknown", "unmapped label"),
                                       option("combo", "amoxicillin/clavulanate potassium"),
                                       option("proposed", "metformin")), summary)
    generic, unknown, combo, proposed = result.options
    assert any(issue.code == "treatment_details_not_supplied" for issue in generic.missing_information)
    assert "exact_catalog_identity_unavailable" in unknown.unsupported_claims
    assert "combination_product_comparison_unsupported" in combo.unsupported_claims
    assert combo.documented_medication_evidence == ()
    assert proposed.catalog_ingredient_id == "metformin" and proposed.documented_medication_evidence == ()
    assert "proposed_medication_safety_assessment" in proposed.checks_not_performed
    assert any(issue.code == "medication_details_not_supplied" for issue in proposed.missing_information)
    assert "no_finding_does_not_establish_safety" in proposed.limitations


def test_documented_course_statuses_and_existing_findings_keep_original_scope():
    actual = course("actual", "amoxicillin")
    meds = (
        actual, course("history", "amoxicillin", kind=EvidenceKind.MENTION),
        course("reported", "amoxicillin", kind=EvidenceKind.REPORTED_USE, verification="patient_reported"),
        course("extracted", "amoxicillin", kind=EvidenceKind.EXTRACTION, verification="unverified"),
        course("stopped", "amoxicillin", end=END, outcome="discontinued"),
        course("prescription", "amoxicillin", kind=EvidenceKind.PRESCRIPTION),
        course("unrelated", "metformin"),
    )
    source = capture(medications=meds)
    facts = (AllergyEvidence(fact("known"), "amoxicillin"), AllergyEvidence(fact("unrelated-fact"), "unrelated"))
    context = _BoundSafetyContext(source.state.snapshot_id,
                                  SafetyContext(PATIENT, reconcile(*meds).snapshot_id, allergies=facts))
    summary = _summarize(source, safety_context=context)
    matched, _ = _compare(PATIENT, request(option(name="Amoxil"), other()), summary).options
    statuses = {row.status for row in matched.documented_medication_evidence}
    assert statuses == {MedicationStatus.ACTIVE, MedicationStatus.HISTORICAL, MedicationStatus.REPORTED,
                        MedicationStatus.EXTRACTION, MedicationStatus.DISCONTINUED, MedicationStatus.UNKNOWN}
    assert {ref.evidence_id for ref in summary.medication_safety.exposures if ref.eligibility == "eligible"} >= {actual.evidence_id}
    found, = [row for row in matched.existing_course_safety if row.findings]
    assert found.evidence_scope == "existing_documented_courses_only"
    assert set(found.source_ids) == {actual.evidence_id, "known"}
    assert found.supporting_measurements == facts[:1]
    assert "unrelated-fact" not in matched.source_references and meds[-1].evidence_id not in matched.source_references
    assert all("proposed" not in row.status for row in matched.existing_course_safety)
    assert "proposed_medication_safety_assessment" in matched.checks_not_performed
    assert any(row.evidence.kind is EvidenceKind.PRESCRIPTION and row.status is MedicationStatus.UNKNOWN
               for row in matched.documented_medication_evidence)
    assert any(issue.details == ("verified_renal_context",) for issue in matched.missing_information)


def test_explicit_observation_reference_preserves_corrections_and_avoids_unrelated_values():
    original = observation(1, superseded_by=identifier(2))
    corrected = observation(2, value=99, corrects_event_id=identifier(1), correction_status="linked", event_revision=2)
    conflict = observation(3, value=105)
    unrelated = observation(4, "sodium", 138, "mEq/L")
    summary = _summarize(capture(original, corrected, conflict, unrelated))
    first, second = _compare(PATIENT, request(
        other(observation_ids=(identifier(1), identifier(17))), option(),
    ), summary).options
    assert [item.observation.event_id for item in first.observations] == [identifier(1), identifier(2)]
    assert first.observations[0].directly_selected and not first.observations[0].eligible_for_current_use
    assert not first.observations[1].directly_selected and not first.observations[1].eligible_for_current_use
    assert first.observations[1].observation.measurement.unit == "mg/dL"
    assert first.observations[1].observation.measurement.effective.precision == "day"
    assert "missing_specimen" in first.observations[1].context_gaps and first.conflicting_information
    assert any("observation_reference_unavailable" == issue.code for issue in first.missing_information)
    assert not second.observations and identifier(4) not in first.source_references


def test_mixed_or_cross_patient_snapshots_fail_closed():
    summary = _summarize(capture(observation()))
    inputs = request(option(), other())
    different = _summarize(capture())
    for patient, data in (("other", summary), (PATIENT, replace(summary, descriptive_trends=different.descriptive_trends))):
        with pytest.raises(DocumentServiceError, match="clinical_evidence_unavailable"):
            _compare(patient, inputs, data)


def test_unresolved_course_identity_cannot_support_existing_safety_context():
    record = evidence("legacy", course_id=None, verification="chart_recorded")
    summary = _summarize(capture(medications=(record,)))
    matched, _ = _compare(PATIENT, request(option(), other()), summary).options
    assert matched.documented_medication_evidence[0].status is MedicationStatus.UNKNOWN
    assert any(issue.code == "unclear_course_status" for issue in matched.unsupported_evidence)
    assert matched.existing_course_safety == ()
