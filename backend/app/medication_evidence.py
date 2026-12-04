"""Adapters for legacy chart rows and explicitly scoped document candidate evidence."""

from datetime import datetime, timezone
import json
from uuid import UUID

from pydantic import TypeAdapter, ValidationError
from sqlalchemy.exc import SQLAlchemyError

from ai.digital_twin.models import DigitalTwinTimeline
from ai.drugs.drug_database import DRUG_DATABASE

from .document_integration import scoped_actor, scoped_record
from .document_lifecycle import DocumentServiceError, require_active
from .document_postgres import PostgresDocumentRepository
from .document_review import Candidate, Decision, Review, accepted_finding, fingerprint
from .longitudinal_state import ClinicalDate
from .manual_clinical_entry import MedicationDetail, manual_entries
from .medication_reconciliation import (
    EvidenceKind, MedicationEvidence, MedicationProvenance, MedicationRegimen, ReconciliationError,
    reconcile_medications,
)
from .postgres_store import lock_workspace_scope
from .reconciled_medication_safety import ReconciledSafetyReport, SafetyContext, evaluate_reconciled_safety

_TWIN = TypeAdapter(DigitalTwinTimeline)


def _instant(value: datetime | None) -> ClinicalDate | None:
    # The legacy store sometimes contains naive timestamps. They carry no reliable offset.
    return ClinicalDate("instant", value.isoformat()) if value is not None and value.utcoffset() is not None else None


def _text(value):
    return value if isinstance(value, str) and value.strip() else None


def _isoformat(value):
    return value.isoformat() if value is not None else None


def legacy_medication_evidence(timeline: DigitalTwinTimeline) -> tuple[MedicationEvidence, ...]:
    """Retain existing chart records without inferring stable course linkage or authorship."""
    rows = []
    patient = timeline.patient
    for item in patient.current_medications:
        name = item.drug_name
        exact_name = name.strip().casefold()
        identity = fingerprint([name, item.event_type.value, item.dose, item.route, item.frequency,
                                _isoformat(item.started_at), _isoformat(item.stopped_at), _isoformat(item.recorded_at),
                                item.prescriber, item.source])
        rows.append(MedicationEvidence(
            patient.patient_id, EvidenceKind.COURSE, identity,
            name, MedicationProvenance("legacy_chart_medication", item.prescriber),
            _instant(item.recorded_at), "chart_recorded", exact_name if exact_name in DRUG_DATABASE else None,
            MedicationRegimen(dose=_text(item.dose), route=_text(item.route), frequency=_text(item.frequency)),
            _instant(item.started_at), _instant(item.stopped_at),
            source_context=item.event_type.value, flags=("legacy_course_identity_unresolved",),
        ))
    return tuple(rows)


def document_medication_evidence(candidate: Candidate, received_at: datetime,
                                 review: Review | None = None) -> MedicationEvidence | None:
    """Project evidence fields only. Acceptance of a document does not authorize use."""
    try:
        extraction = json.loads(candidate.extraction_json)
        finding = extraction["proposed"]
        if finding["kind"] != "medication":
            return None
        verified = False
        if review is not None:
            if (review.patient_id, review.document_id, review.run_id, review.candidate_id) != (
                candidate.patient_id, candidate.document_id, candidate.run_id, candidate.candidate_id,
            ) or (review.review_id != candidate.latest_review_id
                  or review.reviewed_revision + 1 != candidate.revision
                  or review.extraction_json != candidate.extraction_json):
                raise ReconciliationError("invalid_medication_review")
            verified = candidate.terminal and review.decision in {Decision.ACCEPT, Decision.CORRECT}
            if verified:
                corrected = json.loads(review.corrected_json) if review.corrected_json else None
                finding = accepted_finding(extraction, review.decision, corrected)
        effective = finding.get("effective")
        anchors = tuple((anchor["page"], str(UUID(anchor["anchor_id"]))) for anchor in extraction["anchors"])
        if any(type(page) is not int or page < 1 for page, _ in anchors):
            raise ReconciliationError("invalid_medication_evidence")
        return MedicationEvidence(
            candidate.patient_id, EvidenceKind.EXTRACTION, str(candidate.candidate_id), finding["name"],
            MedicationProvenance(
                "document_candidate", review.reviewer_id if verified else None, str(candidate.document_id),
                str(candidate.run_id), str(candidate.candidate_id), str(review.review_id) if review else None,
                str(review.supersedes_review_id) if review and review.supersedes_review_id else None, anchors,
            ),
            _instant(review.reviewed_at if verified else received_at),
            "clinician_verified" if verified else "unverified", finding.get("ingredient_code"),
            MedicationRegimen(dose=finding.get("dose"), route=finding.get("route"), frequency=finding.get("frequency")),
            ClinicalDate(**effective) if effective else None, source_context=extraction["evidence"].get("medication_context"),
            flags=tuple(sorted(set(extraction["flags"]))),
        )
    except ReconciliationError:
        raise
    except (KeyError, TypeError, ValueError, AttributeError):
        raise ReconciliationError("invalid_medication_evidence") from None


def manual_medication_evidence(timeline: DigitalTwinTimeline) -> tuple[MedicationEvidence, ...]:
    """Carry clinician observations into reconciliation without inferring a course."""
    rows = []
    for entry in manual_entries(timeline):
        detail = entry.details
        if not isinstance(detail, MedicationDetail):
            continue
        kind = EvidenceKind.OBSERVATION
        source = "clinician_manual"
        name = detail.name.strip().casefold()
        predecessor = (fingerprint([entry.patient_id, kind, source, str(entry.corrects_event_id)])
                       if entry.corrects_event_id else None)
        rows.append(MedicationEvidence(
            entry.patient_id, kind, str(entry.event_id), detail.name,
            MedicationProvenance(source, entry.author), _instant(entry.recorded_at),
            entry.verification_status, name if name in DRUG_DATABASE else None,
            MedicationRegimen(dose=detail.dose, route=detail.route, frequency=detail.frequency),
            _instant(detail.starts_at), _instant(detail.ends_at), corrects_evidence_id=predecessor,
            source_context=detail.status, flags=("manual_observation_without_course_identity",),
        ))
    return tuple(rows)


class PostgresMedicationEvidenceReader:
    """Internal authorized read. Candidate IDs must be selected explicitly."""

    def __init__(self, documents: PostgresDocumentRepository):
        self.documents = documents

    def evaluate_safety(self, session_token: str, patient_id: str, *, as_of: datetime,
                        candidate_refs: tuple[tuple[UUID, UUID], ...] = (),
                        trusted_context: SafetyContext | None = None) -> ReconciledSafetyReport:
        """Explicit invocation. Reuse authorization before inspecting supplied facts."""
        view = self.load(session_token, patient_id, as_of=as_of, candidate_refs=candidate_refs)
        context = trusted_context if trusted_context is not None else SafetyContext(patient_id, view.snapshot_id)
        return evaluate_reconciled_safety(patient_id, view, context)

    def load(self, session_token: str, patient_id: str, *, as_of: datetime,
             candidate_refs: tuple[tuple[UUID, UUID], ...] = ()):
        self._validate_scope(patient_id, candidate_refs)
        try:
            with self.documents.transaction() as tx:
                lock_workspace_scope(tx.connection, False, patient_id)
                scoped_actor(tx, session_token, patient_id)
                evidence = self._evidence_from_snapshot(tx, patient_id, candidate_refs)
                scoped_actor(tx, session_token, patient_id)
        except (SQLAlchemyError, ValidationError, ReconciliationError):
            raise DocumentServiceError("medication_evidence_unavailable") from None
        return reconcile_medications(patient_id, evidence, as_of=as_of)

    @staticmethod
    def _evidence_from_snapshot(tx, patient_id, candidate_refs):
        """Reuse scoped reads within a caller-authorized transaction."""
        row = tx.execute("SELECT twin FROM medtwin_patients WHERE patient_id = :patient",
                         patient=patient_id).one_or_none()
        if row is None:
            raise DocumentServiceError("not_found")
        evidence = []
        if row.twin is not None:
            timeline = _TWIN.validate_python(row.twin)
            if timeline.patient.patient_id != patient_id:
                raise DocumentServiceError("not_found")
            evidence.extend(legacy_medication_evidence(timeline))
            evidence.extend(manual_medication_evidence(timeline))
        for document_id, candidate_id in sorted({tuple(pair) for pair in candidate_refs}):
            document = scoped_record(tx, patient_id, document_id)
            require_active(document.document, datetime.now(timezone.utc))
            candidate = tx.candidate(patient_id, document_id, candidate_id)
            if candidate is None:
                raise DocumentServiceError("not_found")
            review = None
            if candidate.latest_review_id is not None:
                review = tx.review(patient_id, document_id, candidate.latest_review_id)
                if review is None:
                    raise DocumentServiceError("medication_evidence_unavailable")
            item = document_medication_evidence(candidate, document.received_at, review)
            if item is not None:
                evidence.append(item)
        return tuple(evidence)

    @staticmethod
    def _validate_scope(patient_id, candidate_refs):
        if (not isinstance(patient_id, str) or not patient_id or not isinstance(candidate_refs, (tuple, list))
                or len(candidate_refs) > 100 or any(
                    not isinstance(pair, (tuple, list)) or len(pair) != 2
                    or not all(isinstance(ref, UUID) for ref in pair) for pair in candidate_refs
                )):
            raise DocumentServiceError("invalid_input")
