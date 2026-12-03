"""Internal read-only evidence for clinician review, with one authorized source snapshot."""

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from uuid import UUID

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from .clinical_history_projection import PostgresClinicalHistoryProjection
from .clinical_publication_postgres import PostgresPublicationSnapshot
from .disease_risk_readiness import RELEASES, ModelReadiness, assess_model_readiness
from .document_integration import scoped_actor
from .document_lifecycle import DocumentServiceError
from .document_postgres import PostgresDocumentRepository
from .document_review import fingerprint
from .longitudinal_state import LongitudinalState, Observation, StateInputError
from .longitudinal_trends import TrendSummary, summarize_trends
from .medication_evidence import PostgresMedicationEvidenceReader
from .medication_reconciliation import (
    MedicationEvidence, MedicationStatus, ReconciliationError, ReconciliationView, reconcile_medications,
)
from .postgres_store import lock_workspace_scope
from .reconciled_medication_safety import (
    AllergyEvidence, ConditionEvidence, ExposureDecision, RenalEvidence, SafetyContext, evaluate_reconciled_safety,
)


@dataclass(frozen=True)
class EvidenceIssue:
    domain: str
    code: str
    details: tuple[str, ...]
    source_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class RuleEvidence:
    finding_id: str
    rule_id: str
    severity: str | None
    supporting_evidence_ids: tuple[str, ...]
    clinician_review_required: bool


@dataclass(frozen=True)
class SafetyCheckEvidence:
    category: str
    ingredients: tuple[str, ...]
    source_ids: tuple[str, ...]
    status: str
    limitations: tuple[str, ...]
    findings: tuple[RuleEvidence, ...]


@dataclass(frozen=True)
class MedicationSafetyEvidence:
    catalog_version: str
    exposures: tuple[ExposureDecision, ...]
    checks: tuple[SafetyCheckEvidence, ...]
    supporting_facts: tuple[AllergyEvidence | ConditionEvidence | RenalEvidence, ...]
    missing_context: tuple[str, ...]
    limitation: str


@dataclass(frozen=True)
class ClinicalEvidenceSummary:
    patient_id: str
    source_snapshot_id: str
    clinical_snapshot_id: str
    medication_snapshot_id: str
    generated_at: datetime
    eligible_observations: tuple[Observation, ...]
    latest_observations: tuple[tuple[str, Observation], ...]
    measurement_timeline: tuple[Observation, ...]
    correction_history: tuple[Observation, ...]
    descriptive_trends: TrendSummary
    medication_reconciliation: ReconciliationView
    medication_safety: MedicationSafetyEvidence
    model_readiness: tuple[ModelReadiness, ...]
    missing_information: tuple[EvidenceIssue, ...]
    conflicting_evidence: tuple[EvidenceIssue, ...]
    unsupported_evidence: tuple[EvidenceIssue, ...]
    limitations: tuple[str, ...] = (
        "descriptive_trends_do_not_establish_clinical_change",
        "model_readiness_is_not_a_prediction",
        "clinical_validation_not_established",
    )


@dataclass(frozen=True)
class _CapturedEvidence:
    patient_id: str
    captured_at: datetime
    state: LongitudinalState
    medications: tuple[MedicationEvidence, ...]


@dataclass(frozen=True)
class _BoundSafetyContext:
    """Internal trusted facts. Both component snapshots must match the capture."""

    clinical_snapshot_id: str
    context: SafetyContext


_MEASUREMENT_GAPS = {
    "missing_value", "missing_unit", "missing_clinical_date",
}
_MEASUREMENT_CONFLICTS = {
    "conflicting_measurements", "ambiguous_date_overlap", "unresolved_correction", "unresolved_successor",
}


def _safety(patient_id, state, medications, supplied):
    context = SafetyContext(patient_id, medications.snapshot_id)
    if supplied is not None:
        if supplied.clinical_snapshot_id != state.snapshot_id:
            raise StateInputError("safety_clinical_snapshot_mismatch")
        context = supplied.context
    facts = (*context.allergies, *context.conditions, *context.renal)
    med_ids = {record.evidence.evidence_id for record in medications.timeline}
    if any(fact.source.evidence_id in med_ids for fact in facts):
        raise ReconciliationError("conflicting_safety_evidence_identity")
    report = evaluate_reconciled_safety(patient_id, medications, context)
    # The upstream catalog can include treatment-oriented text. Keep the
    # evidence identifiers, existing severity and check limitations only.
    result = tuple(SafetyCheckEvidence(
        check.category, check.ingredients, check.evidence_ids, check.status, check.limitations,
        tuple(RuleEvidence(finding.finding_id, finding.rule_id, finding.severity, finding.evidence_ids,
                           finding.clinician_review_required) for finding in check.findings),
    ) for check in sorted(report.checks, key=lambda check: (check.category, check.ingredients, check.evidence_ids)))
    ids = {identity for check in result for identity in check.source_ids}
    cited = {fact.source.evidence_id: fact for fact in facts if fact.source.evidence_id in ids}
    supporting_facts = tuple(cited[identity] for identity in sorted(cited))
    missing = []
    for domain, category, available in (
        ("verified_allergy_history", "recorded_allergy", context.allergies),
        ("verified_clinical_conditions", "documented_condition", context.conditions),
        ("verified_renal_context", "renal_context", context.renal),
    ):
        if not available or any(check.category == category and
                            (check.status == "insufficient_evidence" or "some_context_unverified" in check.limitations)
                            for check in result):
            missing.append(domain)
    missing.append("hepatic_context_not_integrated")
    return MedicationSafetyEvidence(report.catalog_version, report.exposures, result, supporting_facts, tuple(missing), report.limitation)


def _issues(state, meds, safety, models):
    missing = [EvidenceIssue("measurement", code, ("no_current_eligible_observation",))
               for code in state.missing_measurements]
    missing.extend(EvidenceIssue("medication_safety", "missing_context", (gap,)) for gap in safety.missing_context)
    conflict = [EvidenceIssue("measurement", code, ("latest_observation_withheld",))
                for code in state.withheld_latest]
    unsupported = []
    for observation in state.timeline:
        for reason in observation.issues:
            issue = EvidenceIssue("measurement", observation.code, (reason,), (observation.event_id,))
            target = (missing if reason in _MEASUREMENT_GAPS else
                      conflict if reason in _MEASUREMENT_CONFLICTS else unsupported)
            target.append(issue)

    for record in meds.timeline:
        if record.missing:
            missing.append(EvidenceIssue("medication", "missing_information", record.missing, (record.evidence.evidence_id,)))
        if record.status is MedicationStatus.UNKNOWN and record.superseded_by is None:
            unsupported.append(EvidenceIssue("medication", "unknown_status", (), (record.evidence.evidence_id,)))
    for issue in meds.discrepancies:
        if issue.code != "missing_information":
            target = (unsupported if issue.code in {"duplicate_evidence", "possible_duplicate_entries", "unclear_course_status"}
                      else conflict)
            target.append(EvidenceIssue("medication", issue.code, issue.fields, issue.evidence_ids))
    for exposure in safety.exposures:
        if "unsupported_or_inconsistent_identity" in exposure.reasons:
            unsupported.append(EvidenceIssue("medication", "unsupported_identity", exposure.reasons, (exposure.evidence_id,)))
    for check in safety.checks:
        if check.status == "conflicting_evidence":
            conflict.append(EvidenceIssue("medication_safety", check.category, check.limitations, check.source_ids))
    for model in models:
        if model.missing_features:
            missing.append(EvidenceIssue("model_input", model.contract.model_id, model.missing_features))
        if model.blocking_reasons:
            unsupported.append(EvidenceIssue("model_readiness", model.contract.model_id, model.blocking_reasons))
    return tuple(missing), tuple(conflict), tuple(unsupported)


def _summarize(capture: _CapturedEvidence, *, safety_context: _BoundSafetyContext | None = None):
    """Compose trusted evidence acquired together. This is not an authorization boundary."""
    patient_id, state = capture.patient_id, capture.state
    if not patient_id or state.patient_id != patient_id:
        raise StateInputError("patient_scope_mismatch")
    if capture.captured_at.utcoffset() is None:
        raise StateInputError("invalid_capture_time")
    stamp = capture.captured_at.astimezone(timezone.utc)
    medications = reconcile_medications(patient_id, capture.medications, as_of=stamp)
    trends = summarize_trends(patient_id, state)
    safety = _safety(patient_id, state, medications, safety_context)
    models = tuple(assess_model_readiness(patient_id, state, model_id, trends=trends) for model_id in sorted(RELEASES))
    # Include supplied facts in the identity even when they do not produce a rule finding.
    source = fingerprint({
        "version": 1, "patient": patient_id, "clinical": state.snapshot_id,
        "medication": medications.snapshot_id,
        "context": sorted({fingerprint(asdict(fact)) for fact in (
            *safety_context.context.allergies, *safety_context.context.conditions, *safety_context.context.renal,
        )}) if safety_context is not None else [],
    })
    missing, conflict, unsupported = _issues(state, medications, safety, models)
    return ClinicalEvidenceSummary(
        patient_id, source, state.snapshot_id, medications.snapshot_id, stamp,
        state.active, state.latest, state.timeline, trends.correction_history, trends,
        medications, safety, models, missing, conflict, unsupported,
    )


class PostgresClinicalEvidenceReader:
    """Capture from a single PostgreSQL snapshot under existing clinician authorization."""

    def __init__(self, documents: PostgresDocumentRepository):
        self.documents = documents
        self.history = PostgresClinicalHistoryProjection(documents)

    def load(self, session_token: str, patient_id: str, *,
             candidate_refs: tuple[tuple[UUID, UUID], ...] = (), page_size: int = 100) -> ClinicalEvidenceSummary:
        PostgresMedicationEvidenceReader._validate_scope(patient_id, candidate_refs)
        if type(page_size) is not int or not 1 <= page_size <= 100:
            raise DocumentServiceError("invalid_input")
        try:
            with self.documents.transaction() as tx:
                # This must precede the first query in the transaction. Row
                # locks used by authorization preclude SQL READ ONLY mode.
                tx.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
                lock_workspace_scope(tx.connection, False, patient_id)
                scoped_actor(tx, session_token, patient_id)
                stamp = tx.execute("SELECT clock_timestamp()").scalar_one()
                state = self.history._state_from_snapshot(
                    PostgresPublicationSnapshot(tx.connection, tx.cursor_key), patient_id, page_size=page_size,
                )
                rows = PostgresMedicationEvidenceReader._evidence_from_snapshot(tx, patient_id, candidate_refs)
                scoped_actor(tx, session_token, patient_id)
            return _summarize(_CapturedEvidence(patient_id, stamp, state, rows))
        except (SQLAlchemyError, ValidationError, ReconciliationError, StateInputError):
            raise DocumentServiceError("clinical_evidence_unavailable") from None
