"""Authorization-aware review orchestration and pure publication preparation."""

from dataclasses import dataclass, field, replace
from datetime import date, datetime, timezone
from enum import StrEnum
from hashlib import sha256
from hmac import compare_digest
import json
import math
import re
from typing import ContextManager, Literal, Protocol
from uuid import UUID, uuid4

from ai.ehr.document_findings import INGREDIENTS, LABS
from ai.ehr.document_processing import KINDS, MAX_DOCUMENT_BYTES, PDF_MEDIA_TYPE

from .document_lifecycle import (
    Document, DocumentServiceError, DocumentState, require_active, require_document,
    transition_document,
)


class Decision(StrEnum):
    ACCEPT = "accept"
    REJECT = "reject"
    CLARIFY = "request_clarification"
    CORRECT = "correct_and_accept"


@dataclass(frozen=True)
class Actor:
    actor_id: str
    role: str


@dataclass(frozen=True)
class Candidate:
    patient_id: str
    document_id: UUID
    candidate_id: UUID
    run_id: UUID
    extraction_json: str = field(repr=False)
    revision: int = 1
    latest_review_id: UUID | None = None
    terminal: bool = False

    @classmethod
    def from_extraction(cls, document: Document, run_id: UUID, extraction: dict) -> "Candidate":
        """Snapshot trusted Phase 2A output under a new scoped identity."""
        return cls(document.patient_id, document.document_id, uuid4(), run_id, canonical(extraction))


@dataclass(frozen=True)
class ReviewRequest:
    candidate_id: UUID
    expected_revision: int
    decision: Decision
    note: str | None = field(default=None, repr=False)
    corrected: dict | None = field(default=None, repr=False)


@dataclass(frozen=True)
class Review:
    review_id: UUID
    patient_id: str
    document_id: UUID
    candidate_id: UUID
    run_id: UUID
    reviewed_revision: int
    supersedes_review_id: UUID | None
    reviewer_id: str
    reviewed_at: datetime
    decision: Decision
    note: str | None = field(repr=False)
    extraction_json: str = field(repr=False)
    corrected_json: str | None = field(repr=False)


@dataclass(frozen=True)
class ReplayScope:
    patient_id: str
    actor_id: str
    operation: Literal["upload", "review"]
    key: UUID


@dataclass(frozen=True)
class Replay:
    fingerprint: str
    result_id: UUID

    def check(self, fingerprint: str) -> UUID:
        if not compare_digest(self.fingerprint, fingerprint):
            raise DocumentServiceError("idempotency_conflict")
        return self.result_id


class IdempotencyReader(Protocol):
    def replay(self, scope: ReplayScope) -> Replay | None: ...


class ReviewTransaction(IdempotencyReader, Protocol):
    """Serialize authorization and retention with writes. Read candidates from the active run."""

    def authenticate(self, session_token: str) -> Actor | None: ...
    def assigned(self, actor_id: str, patient_id: str) -> bool: ...
    def document(self, patient_id: str, document_id: UUID) -> Document | None: ...
    def candidate(self, patient_id: str, document_id: UUID, candidate_id: UUID) -> Candidate | None: ...
    def review(self, patient_id: str, document_id: UUID, review_id: UUID) -> Review | None: ...
    def has_other_open_candidates(self, candidate: Candidate) -> bool: ...

    def commit_review(
        self, document: Document, candidate: Candidate, review: Review,
        scope: ReplayScope, replay: Replay, *, expected_document_revision: int,
        expected_candidate_revision: int,
    ) -> bool:
        """CAS and stage review, revisions, audit and replay together, or stage nothing."""
        ...


class ReviewRepository(Protocol):
    def transaction(self) -> ContextManager[ReviewTransaction]: ...


class UploadReservation(Protocol):
    """Future authorized adapter atomically reserves a key with the document record."""

    def reserve_upload(self, scope: ReplayScope, fingerprint: str, document: Document) -> Replay: ...


def canonical(value: object) -> str:
    try:
        return json.dumps(value, sort_keys=True, allow_nan=False, separators=(",", ":"))
    except (TypeError, ValueError, RecursionError):
        raise DocumentServiceError("invalid_input") from None


def fingerprint(value: object) -> str:
    return sha256(canonical(value).encode()).hexdigest()


def upload_fingerprint(
    content: bytes, kind: str, media_type: str, predecessor: UUID | None = None,
) -> str:
    if len(content) > MAX_DOCUMENT_BYTES:
        raise DocumentServiceError("payload_too_large")
    media_type = media_type.strip().lower()
    if kind not in KINDS or media_type != PDF_MEDIA_TYPE:
        raise DocumentServiceError("invalid_input")
    return fingerprint({
        "operation": "upload", "sha256": sha256(content).hexdigest(), "kind": kind,
        "media_type": media_type, "predecessor": str(predecessor) if predecessor else None,
    })


def clinical_time(value: object) -> date | datetime | None:
    if value is None:
        return None
    if not isinstance(value, dict) or set(value) != {"precision", "value"}:
        raise DocumentServiceError("ineligible_finding")
    raw = value["value"]
    try:
        if value["precision"] == "day" and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", raw):
            return date.fromisoformat(raw)
        if value["precision"] == "instant" and isinstance(raw, str) and not raw.endswith("-00:00") and re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]{1,6})?"
            r"(?:Z|[+-][0-9]{2}:[0-9]{2})", raw,
        ):
            return datetime.fromisoformat(raw)
    except (ValueError, TypeError):
        pass
    raise DocumentServiceError("ineligible_finding")


def nonempty_text(value: object, maximum: int = 240) -> bool:
    return isinstance(value, str) and bool(value.strip()) and len(value) <= maximum


def validate_finding(finding: dict) -> None:
    kind = finding.get("kind")
    effective = clinical_time(finding.get("effective"))
    if kind == "observation":
        name, value, unit = (finding.get(key) for key in ("name", "value", "unit"))
        lab = LABS.get(name.lower()) if isinstance(name, str) else None
        if (set(finding) == {"kind", "name", "code", "value", "unit", "effective"}
                and lab and finding["code"] == lab[0] and isinstance(unit, str) and unit in lab[1]
                and type(value) in (int, float) and abs(value) <= 1e30 and math.isfinite(value)
                and effective is not None):
            return
    elif kind == "medication":
        code = finding.get("ingredient_code")
        if (set(finding) == {"kind", "name", "ingredient_code", "dose", "route", "frequency", "effective"}
                and nonempty_text(finding["name"]) and isinstance(code, str) and code in INGREDIENTS
                and finding["name"].lower() == code
                and all(finding[key] is None or nonempty_text(finding[key])
                        for key in ("dose", "route", "frequency"))):
            return
    elif kind == "clinical_term":
        if (set(finding) == {"kind", "code", "text", "effective"} and finding["code"] is None
                and nonempty_text(finding["text"])):
            return
    raise DocumentServiceError("ineligible_finding")


def accepted_finding(extraction: dict, decision: Decision, corrected: dict | None) -> dict:
    original = extraction["proposed"]
    flags = set(extraction["flags"])
    # Source conflicts need a separate reconciliation decision. A value edit cannot resolve one.
    if not extraction["anchors"] or flags & {
        "potential_lab_conflict", "conflicting_dates", "excess_date_labels",
        "ambiguous_medication_date_scope", "patient_identity_conflict",
    }:
        raise DocumentServiceError("ineligible_finding")
    if decision is Decision.CORRECT:
        if (not isinstance(corrected, dict) or corrected.get("kind") != original["kind"]):
            raise DocumentServiceError("invalid_correction")
        finding = corrected
    else:
        tolerated = {"missing_date"} if original["kind"] != "observation" else set()
        if original["kind"] == "medication":
            tolerated |= {"missing_dose", "missing_route", "missing_frequency"}
        if original["kind"] == "observation" and original["code"] is None:
            tolerated |= {"unmapped_test", "missing_unit", "non_numeric_result", "missing_date"}
        if flags - tolerated:
            raise DocumentServiceError("ineligible_finding")
        finding = original
    if original["kind"] == "observation" and original["code"] is None and finding.get("code") is None:
        if (set(finding) != {"kind", "name", "code", "unit", "value", "effective"}
                or not nonempty_text(finding.get("name"), 96)
                or finding["unit"] is not None and not nonempty_text(finding["unit"], 64)
                or finding["value"] is not None and (
                    type(finding["value"]) not in (int, float) or not abs(finding["value"]) <= 1e30
                )
                or finding["effective"] is not None and clinical_time(finding["effective"]) is None):
            raise DocumentServiceError("ineligible_finding")
    else:
        validate_finding(finding)
    return finding


def prepare_history_event(review: Review) -> dict:
    """Propose a chart observation from a committed review. No writes occur here."""
    if review.decision not in {Decision.ACCEPT, Decision.CORRECT}:
        raise DocumentServiceError("review_not_accepted")
    extraction = json.loads(review.extraction_json)
    corrected = json.loads(review.corrected_json) if review.corrected_json else None
    finding = accepted_finding(extraction, review.decision, corrected)
    if finding["kind"] != "observation" or extraction["proposed"]["code"] is None:
        raise DocumentServiceError("unsupported_publication")
    validate_finding(finding)
    return {
        "event_type": "observation", "patient_id": review.patient_id,
        "document_id": str(review.document_id), "candidate_id": str(review.candidate_id),
        "run_id": str(review.run_id), "review_id": str(review.review_id),
        "reviewed_revision": review.reviewed_revision,
        "reviewer_id": review.reviewer_id, "reviewed_at": review.reviewed_at.isoformat(),
        "verification_status": "clinician_verified", "effective": finding["effective"],
        "original": extraction["proposed"], "corrected": corrected, "finding": finding,
        "source_anchors": extraction["anchors"], "source_evidence": extraction["evidence"],
        "quality_flags": extraction["flags"], "parser_version": extraction["parser_version"],
    }


class DocumentReviewService:
    def __init__(self, repository: ReviewRepository):
        self.repository = repository

    def submit(
        self, *, session_token: str | None, patient_id: str, document_id: UUID,
        request: ReviewRequest, idempotency_key: UUID,
    ) -> Review:
        with self.repository.transaction() as tx:
            actor = tx.authenticate(session_token) if session_token else None
            if actor is None:
                raise DocumentServiceError("session_required")
            if actor.role != "clinician_reviewer":
                raise DocumentServiceError("forbidden")
            if not tx.assigned(actor.actor_id, patient_id):
                raise DocumentServiceError("not_found")
            document = require_document(tx.document(patient_id, document_id), patient_id, document_id)
            now = datetime.now(timezone.utc)
            require_active(document, now)
            return self._submit(tx, actor, document, request, idempotency_key, now)

    def _submit(
        self, tx: ReviewTransaction, actor: Actor, document: Document,
        request: ReviewRequest, key: UUID, now: datetime,
    ) -> Review:
        try:
            decision = Decision(request.decision)
        except ValueError:
            raise DocumentServiceError("invalid_input") from None
        if (type(request.expected_revision) is not int or request.expected_revision < 1
                or request.note is not None and not nonempty_text(request.note, 2000)
                or (decision is Decision.CORRECT) != (request.corrected is not None)
                or decision is Decision.CORRECT and request.note is None):
            raise DocumentServiceError("invalid_input")
        corrected_json = canonical(request.corrected) if request.corrected is not None else None
        digest = fingerprint({
            "document": str(document.document_id), "candidate": str(request.candidate_id),
            "revision": request.expected_revision, "decision": decision,
            "note": request.note, "corrected": corrected_json,
        })
        scope = ReplayScope(document.patient_id, actor.actor_id, "review", key)
        if replay := tx.replay(scope):
            saved = tx.review(document.patient_id, document.document_id, replay.check(digest))
            if saved is None or (saved.patient_id, saved.document_id, saved.reviewer_id) != (
                document.patient_id, document.document_id, actor.actor_id,
            ):
                raise DocumentServiceError("review_unavailable")
            return saved
        if document.state is not DocumentState.REVIEW_REQUIRED:
            raise DocumentServiceError("document_not_ready")
        candidate = tx.candidate(document.patient_id, document.document_id, request.candidate_id)
        if candidate is None or (candidate.patient_id, candidate.document_id, candidate.candidate_id) != (
            document.patient_id, document.document_id, request.candidate_id,
        ):
            raise DocumentServiceError("not_found")
        if candidate.revision != request.expected_revision or candidate.terminal:
            raise DocumentServiceError("stale_revision")
        if decision in {Decision.ACCEPT, Decision.CORRECT}:
            accepted_finding(json.loads(candidate.extraction_json), decision,
                             json.loads(corrected_json) if corrected_json else None)
        review = Review(
            uuid4(), document.patient_id, document.document_id, candidate.candidate_id,
            candidate.run_id, candidate.revision, candidate.latest_review_id,
            actor.actor_id, now, decision, request.note, candidate.extraction_json, corrected_json,
        )
        terminal = decision is not Decision.CLARIFY
        updated_candidate = replace(
            candidate, revision=candidate.revision + 1, latest_review_id=review.review_id, terminal=terminal,
        )
        if terminal and not tx.has_other_open_candidates(candidate):
            updated_document = transition_document(document, DocumentState.REVIEWED, document.revision, now=now)
        else:
            updated_document = replace(document, revision=document.revision + 1)
        if not tx.commit_review(
            updated_document, updated_candidate, review, scope, Replay(digest, review.review_id),
            expected_document_revision=document.revision, expected_candidate_revision=candidate.revision,
        ):
            raise DocumentServiceError("stale_revision")
        return review
