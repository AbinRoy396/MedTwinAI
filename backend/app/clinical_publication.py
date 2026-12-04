"""Read-only preparation for eventual publication of reviewed laboratory findings."""

from dataclasses import dataclass, field
from datetime import datetime, timezone
import json
from typing import ContextManager, Literal, Protocol
from uuid import UUID, uuid5

from ai.ehr.document_findings import LABS

from .document_lifecycle import Document, DocumentServiceError, DocumentState, require_active, require_document
from .document_review import (
    Actor, Candidate, Decision, Review, clinical_time, fingerprint, prepare_history_event, validate_finding,
)

EVENT_NAMESPACE = UUID("1bd23723-c7ff-4e57-9267-84e36a2d046b")
LAB_UNITS = {code: units for code, units in LABS.values()}
CORRECTABLE_FLAGS = {
    "missing_date", "ambiguous_date", "missing_unit", "unsupported_unit", "unparsed_value",
    "ocr_unverified_reading",
}


@dataclass(frozen=True)
class HistoryLab:
    """Scoped chart comparison row from a trusted reader, including legacy observations."""

    patient_id: str
    event_id: str
    code: str
    value: float | None
    unit: str | None
    effective: dict | None
    document_id: UUID | None = None
    superseded_by: str | None = None


@dataclass(frozen=True)
class PublicationConflict:
    code: str
    existing_event_id: str
    existing_document_id: UUID | None
    blocking: bool = True


@dataclass(frozen=True)
class PublicationReceipt:
    """Commit evidence from the publication transaction."""

    patient_id: str
    event_id: UUID
    fingerprint: str
    published_at: datetime
    review_id: UUID
    event_revision: int = 1
    status: Literal["committed"] = "committed"


@dataclass(frozen=True)
class PublicationPlan:
    event_id: UUID
    fingerprint: str
    expected_document_revision: int
    expected_candidate_revision: int
    event: dict = field(repr=False)
    conflicts: tuple[PublicationConflict, ...] = ()
    existing_receipt: PublicationReceipt | None = None

    @property
    def eligible(self) -> bool:
        return self.existing_receipt is None and not any(conflict.blocking for conflict in self.conflicts)


class PublicationSnapshot(Protocol):
    """Scoped, trusted reads. All chart-affecting observations must enter comparisons."""

    def authenticate(self, session_token: str) -> Actor | None: ...
    def assigned(self, actor_id: str, patient_id: str) -> bool: ...
    def document(self, patient_id: str, document_id: UUID) -> Document | None: ...
    def candidate(self, patient_id: str, document_id: UUID, candidate_id: UUID) -> Candidate | None: ...
    def review(self, patient_id: str, document_id: UUID, review_id: UUID) -> Review | None: ...
    def history_labs(self, patient_id: str, code: str) -> tuple[HistoryLab, ...]: ...
    def publication_receipt(self, patient_id: str, event_id: UUID) -> PublicationReceipt | None: ...


class PublicationRepository(Protocol):
    def snapshot(self) -> ContextManager[PublicationSnapshot]: ...


class ClinicalPublicationTransaction(Protocol):
    def publish(self, session_token: str, plan: PublicationPlan) -> PublicationReceipt:
        """Rebuild the plan from trusted rows, revalidate authorization and both revisions,
        serialize patient/lab conflict checks and idempotency, then commit history,
        provenance, audit and receipt together. On error roll back everything.

        The plan is advisory. No route invokes this operation.
        """
        ...


def verified_proposal(
    document: Document, candidate: Candidate, review: Review, *, corrects_event_id: str | None = None,
) -> dict:
    """Pure mapping from an already-authorized, scoped review snapshot."""
    if not document.patient_id or (document.patient_id, document.document_id) != (
        candidate.patient_id, candidate.document_id,
    ) or (candidate.patient_id, candidate.document_id, candidate.candidate_id, candidate.run_id) != (
        review.patient_id, review.document_id, review.candidate_id, review.run_id,
    ):
        raise DocumentServiceError("not_found")
    if review.decision not in {Decision.ACCEPT, Decision.CORRECT}:
        raise DocumentServiceError("review_not_accepted")
    if (not candidate.terminal or candidate.latest_review_id != review.review_id
            or candidate.revision != review.reviewed_revision + 1
            or candidate.extraction_json != review.extraction_json):
        raise DocumentServiceError("stale_revision")
    if not review.reviewer_id or review.reviewed_at.utcoffset() is None:
        raise DocumentServiceError("invalid_review")
    if corrects_event_id is not None and review.decision is not Decision.CORRECT:
        raise DocumentServiceError("invalid_correction")
    extraction = json.loads(review.extraction_json)
    if extraction["proposed"]["kind"] != "observation" or extraction["proposed"]["code"] is None:
        raise DocumentServiceError("unsupported_publication")
    if review.decision is Decision.CORRECT:
        if not review.note or not review.note.strip() or not review.corrected_json:
            raise DocumentServiceError("invalid_correction")
        if set(extraction["flags"]) - CORRECTABLE_FLAGS:
            raise DocumentServiceError("unresolved_ambiguity")
        finding = json.loads(review.corrected_json)
    else:
        if review.corrected_json is not None:
            raise DocumentServiceError("invalid_review")
        finding = extraction["proposed"]
    if finding.get("effective") is None:
        raise DocumentServiceError("missing_clinical_date")
    if not isinstance(finding.get("unit"), str) or finding["unit"] not in LAB_UNITS.get(finding.get("code"), ()):
        raise DocumentServiceError("incompatible_unit")
    if not extraction.get("anchors") or not all(
        isinstance(anchor.get("anchor_id"), str) and anchor["anchor_id"]
        and type(anchor.get("page")) is int and anchor["page"] >= 1
        and isinstance(anchor.get("text"), str) and anchor["text"].strip()
        for anchor in extraction["anchors"]
    ):
        raise DocumentServiceError("missing_source_evidence")
    event = prepare_history_event(review)
    identity = fingerprint([review.patient_id, str(review.document_id), str(review.candidate_id), str(review.review_id)])
    return {
        **event, "event_id": str(uuid5(EVENT_NAMESPACE, identity)), "event_type": "lab_result",
        "source": "reviewed_document", "publication_status": "proposed", "corrects_event_id": corrects_event_id,
    }


def observation_conflicts(event: dict, history: tuple[HistoryLab, ...]) -> tuple[PublicationConflict, ...]:
    """Detect ambiguity without guessing specimen identities or converting measurement units."""
    finding = event["finding"]
    incoming = clinical_time(event["effective"])
    target = event["corrects_event_id"]
    results = []
    found_target = False
    for row in sorted(history, key=lambda item: item.event_id):
        if row.patient_id != event["patient_id"]:
            raise DocumentServiceError("not_found")
        if row.event_id == target:
            if row.code != finding["code"] or row.superseded_by is not None:
                raise DocumentServiceError("invalid_correction_target")
            found_target = True
            results.append(PublicationConflict("explicit_correction", row.event_id, row.document_id, False))
            continue
        if row.code != finding["code"] or row.superseded_by is not None:
            continue
        try:
            effective = clinical_time(row.effective)
        except DocumentServiceError:
            effective = None
        if effective is None:
            code = "existing_date_unresolved"
        elif isinstance(incoming, datetime) != isinstance(effective, datetime):
            instant, day = (incoming, effective) if isinstance(incoming, datetime) else (effective, incoming)
            # The historical day has no zone. Adjacent UTC dates can overlap it.
            if abs((instant.astimezone(timezone.utc).date() - day).days) > 1:
                continue
            code = "date_precision_overlap"
        elif incoming != effective:
            continue
        elif row.unit != finding["unit"]:
            code = "incompatible_units"
        elif row.value is None:
            code = "existing_value_unresolved"
        elif row.value == finding["value"]:
            code = "possible_duplicate"
        elif row.document_id is not None and str(row.document_id) != event["document_id"]:
            code = "contradictory_documents"
        else:
            code = "conflicting_measurements"
        results.append(PublicationConflict(code, row.event_id, row.document_id))
    if target is not None and not found_target:
        raise DocumentServiceError("invalid_correction_target")
    return tuple(results)


class ClinicalPublicationPreparation:
    """Build plans without any method capable of publishing them."""

    def __init__(self, repository: PublicationRepository):
        self.repository = repository

    def prepare(
        self, session_token: str | None, patient_id: str, document_id: UUID, review_id: UUID | None,
        *, corrects_event_id: str | None = None,
    ) -> PublicationPlan:
        with self.repository.snapshot() as tx:
            return prepare_publication(tx, session_token, patient_id, document_id, review_id,
                                       corrects_event_id=corrects_event_id)


def prepare_publication(
    tx: PublicationSnapshot, session_token: str | None, patient_id: str, document_id: UUID,
    review_id: UUID | None, *, corrects_event_id: str | None = None,
) -> PublicationPlan:
    """Rebuild a proposal from trusted data on the caller's snapshot or transaction."""
    actor = tx.authenticate(session_token) if session_token else None
    if actor is None:
        raise DocumentServiceError("session_required")
    if actor.role != "clinician_reviewer":
        raise DocumentServiceError("forbidden")
    if not patient_id or not tx.assigned(actor.actor_id, patient_id):
        raise DocumentServiceError("not_found")
    document = require_document(tx.document(patient_id, document_id), patient_id, document_id)
    require_active(document, datetime.now(timezone.utc))
    if document.state not in {DocumentState.REVIEW_REQUIRED, DocumentState.REVIEWED} or review_id is None:
        raise DocumentServiceError("review_pending")
    review = tx.review(patient_id, document_id, review_id)
    if review is None or (review.patient_id, review.document_id, review.review_id) != (
        patient_id, document_id, review_id,
    ):
        raise DocumentServiceError("not_found")
    if actor.actor_id != review.reviewer_id:
        raise DocumentServiceError("forbidden")
    candidate = tx.candidate(patient_id, document_id, review.candidate_id)
    if candidate is None:
        raise DocumentServiceError("stale_revision")
    event = verified_proposal(document, candidate, review, corrects_event_id=corrects_event_id)
    event_id = UUID(event["event_id"])
    digest = fingerprint(event)
    receipt = tx.publication_receipt(patient_id, event_id)
    if receipt is not None:
        if (receipt.patient_id, receipt.event_id, receipt.fingerprint, receipt.review_id, receipt.status) != (
            patient_id, event_id, digest, review_id, "committed",
        ):
            raise DocumentServiceError("idempotency_conflict")
        conflicts = ()
    else:
        conflicts = observation_conflicts(event, tx.history_labs(patient_id, event["finding"]["code"]))
    return PublicationPlan(event_id, digest, document.revision, candidate.revision,
                           event, conflicts, receipt)


def digital_twin_observation(
    plan: PublicationPlan, committed: PublicationReceipt | None, *, superseded_by: str | None = None,
) -> dict | None:
    """Pure handoff for a future committed-read projection. Never updates a Twin."""
    if committed is None or superseded_by is not None or any(item.blocking for item in plan.conflicts):
        return None
    event = plan.event
    if (event.get("verification_status") != "clinician_verified" or event.get("event_type") != "lab_result"
            or event.get("finding", {}).get("kind") != "observation"
            or not event.get("source_anchors") or event.get("effective") is None
            or committed.published_at.utcoffset() is None
            or committed.status != "committed" or committed.event_revision < 1
            or str(committed.review_id) != event.get("review_id")
            or (committed.patient_id, str(committed.event_id), committed.fingerprint)
            != (event.get("patient_id"), event.get("event_id"), fingerprint(event))
            or committed.event_id != plan.event_id or committed.fingerprint != plan.fingerprint):
        return None
    validate_finding(event["finding"])
    # A JSON copy keeps the returned projection independent of the proposal.
    return json.loads(json.dumps({
        **event, "publication_status": "published", "published_at": committed.published_at.isoformat(),
        "event_revision": committed.event_revision,
    }))
