"""Internal document lifecycle and private-storage ports."""

from dataclasses import dataclass, replace
from datetime import datetime, timezone
from enum import StrEnum
from hashlib import sha256
from hmac import compare_digest
from typing import Protocol
from uuid import UUID


class DocumentServiceError(ValueError):
    """Carries a stable code without exposing clinical content."""


class DocumentState(StrEnum):
    QUARANTINED = "quarantined"
    QUEUED = "queued"
    EXTRACTING = "extracting"
    REVIEW_REQUIRED = "review_required"
    REVIEWED = "reviewed"
    FAILED = "failed"
    REJECTED = "rejected"
    EXPIRED = "expired"


TRANSITIONS = {
    DocumentState.QUARANTINED: {DocumentState.QUEUED, DocumentState.REJECTED, DocumentState.FAILED},
    DocumentState.QUEUED: {DocumentState.EXTRACTING, DocumentState.FAILED, DocumentState.REJECTED},
    DocumentState.EXTRACTING: {DocumentState.REVIEW_REQUIRED, DocumentState.FAILED, DocumentState.REJECTED},
    DocumentState.REVIEW_REQUIRED: {DocumentState.REVIEWED},
    DocumentState.REVIEWED: set(),
    DocumentState.FAILED: {DocumentState.QUARANTINED},
    DocumentState.REJECTED: set(),
    DocumentState.EXPIRED: set(),
}


@dataclass(frozen=True)
class Document:
    patient_id: str
    document_id: UUID
    state: DocumentState = DocumentState.QUARANTINED
    revision: int = 1
    expires_at: datetime | None = None


class PrivateDocumentStorage(Protocol):
    """Private, patient-scoped references. The adapter enforces ownership on every use."""

    def stage(self, patient_id: str, document_id: UUID, content: bytes, digest: str) -> str: ...

    def read(self, patient_id: str, document_id: UUID, reference: str) -> bytes: ...

    def purge(self, patient_id: str, document_id: UUID, reference: str) -> None: ...


class DocumentRetentionPolicy(Protocol):
    def expires_at(self, patient_id: str, kind: str, received_at: datetime) -> datetime | None: ...


def require_document(document: Document | None, patient_id: str, document_id: UUID) -> Document:
    if document is None or (document.patient_id, document.document_id) != (patient_id, document_id):
        raise DocumentServiceError("not_found")
    return document


def verify_integrity(content: bytes, expected_sha256: str) -> None:
    if not compare_digest(sha256(content).hexdigest(), expected_sha256):
        raise DocumentServiceError("integrity_failure")


def require_active(document: Document, now: datetime) -> None:
    if (document.state is DocumentState.EXPIRED
            or document.expires_at is not None and now >= document.expires_at):
        raise DocumentServiceError("document_expired")


def transition_document(
    document: Document, target: DocumentState, expected_revision: int, *, now: datetime | None = None,
) -> Document:
    """Prepare a transition. The repository must compare and swap the revision."""
    now = now if now is not None else datetime.now(timezone.utc)
    if document.revision != expected_revision:
        raise DocumentServiceError("stale_document")
    if target is DocumentState.EXPIRED:
        if (document.state is DocumentState.EXPIRED or document.expires_at is None
                or now < document.expires_at):
            raise DocumentServiceError("invalid_transition")
    else:
        require_active(document, now)
        if target not in TRANSITIONS[document.state]:
            raise DocumentServiceError("invalid_transition")
    return replace(document, state=target, revision=document.revision + 1)
