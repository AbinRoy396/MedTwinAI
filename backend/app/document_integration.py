"""Storage and transaction contracts for the disabled document API."""

from contextlib import AbstractContextManager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from hashlib import sha256
import re
from typing import Protocol
from uuid import UUID, uuid4

from ai.ehr.document_processing import DocumentError, MAX_DOCUMENT_BYTES, process_document, process_photo

from .document_lifecycle import (
    Document, DocumentRetentionPolicy, DocumentServiceError, DocumentState,
    PrivateDocumentStorage, require_active, require_document, transition_document, verify_integrity,
)
from .document_review import (
    Actor, Candidate, DocumentReviewService, Replay, ReplayScope, Review, ReviewRepository,
    ReviewRequest, ReviewTransaction, upload_fingerprint,
)


@dataclass(frozen=True)
class DocumentRecord:
    document: Document
    kind: str
    media_type: str
    received_at: datetime
    uploader_id: str
    digest: str = field(repr=False)
    blob_reference: str = field(repr=False)
    byte_count: int
    supersedes_document_id: UUID | None = None
    failure_code: str | None = None
    retryable: bool = False


@dataclass(frozen=True)
class UploadReceipt:
    status_code: int
    record: DocumentRecord


@dataclass(frozen=True)
class AuditRecord:
    patient_id: str
    document_id: UUID
    actor_id: str
    action: str
    recorded_at: datetime


@dataclass(frozen=True)
class ExtractionRun:
    run_id: UUID
    patient_id: str
    document_id: UUID
    document_revision: int
    result: str
    candidates: tuple[Candidate, ...] = field(default=(), repr=False)
    page_issues: tuple[tuple[int, str], ...] = ()
    pages: tuple[dict, ...] = field(default=(), repr=False)


class DocumentTransaction(ReviewTransaction, Protocol):
    """All successful writes and their audit rows share the context's commit."""

    def record(self, patient_id: str, document_id: UUID) -> DocumentRecord | None: ...
    def lock_upload_scope(self, patient_id: str) -> None:
        """Serialize keys, duplicate bytes and predecessor changes for the patient."""
        ...
    def upload_receipt(self, scope: ReplayScope) -> UploadReceipt | None: ...
    def duplicate(self, patient_id: str, kind: str, digest: str,
                  predecessor: UUID | None) -> DocumentRecord | None: ...
    def is_latest_version(self, patient_id: str, document_id: UUID) -> bool: ...
    def save_upload(self, scope: ReplayScope, replay: Replay, receipt: UploadReceipt,
                    audit: AuditRecord, *, new_document: bool) -> None: ...
    def candidate_page(
        self, patient_id: str, document_id: UUID, revision: int, limit: int, cursor: str | None,
    ) -> tuple[tuple[Candidate, ...], str | None]:
        """Bind an opaque cursor to scope, active run, revision and expiry."""
        ...


class DocumentRepository(Protocol):
    def transaction(self) -> AbstractContextManager[DocumentTransaction]: ...


class ExtractionRepository(Protocol):
    def record(self, patient_id: str, document_id: UUID) -> DocumentRecord | None: ...
    def enqueue(self, document: Document, audit: AuditRecord, *, expected_revision: int) -> bool:
        """CAS quarantine to queued, record audit, and reserve one durable job."""
        ...
    def claim(self, patient_id: str, document_id: UUID, run_id: UUID) -> DocumentRecord | None:
        """CAS queued to extracting and bind the run after checking scope and retention."""
        ...
    def finish(self, document: Document, run: ExtractionRun, audit: AuditRecord,
               *, expected_revision: int, failure_code: str | None, retryable: bool) -> bool:
        """CAS the active, unexpired run and commit candidate snapshots and audit together."""
        ...


def scoped_record(
    source: DocumentTransaction | ExtractionRepository, patient_id: str, document_id: UUID,
) -> DocumentRecord:
    record = source.record(patient_id, document_id)
    require_document(record.document if record else None, patient_id, document_id)
    assert record is not None
    return record


def scoped_actor(tx: DocumentTransaction, token: str | None, patient_id: str) -> Actor:
    actor = tx.authenticate(token) if token else None
    if actor is None:
        raise DocumentServiceError("session_required")
    if actor.role not in {"clinician_reviewer", "doctor", "patient"}:
        raise DocumentServiceError("forbidden")
    if not tx.assigned(actor.actor_id, patient_id):
        raise DocumentServiceError("not_found")
    return actor


def verified_bytes(storage: PrivateDocumentStorage, record: DocumentRecord) -> bytes:
    doc = record.document
    content = storage.read(doc.patient_id, doc.document_id, record.blob_reference)
    if len(content) != record.byte_count or len(content) > MAX_DOCUMENT_BYTES:
        raise DocumentServiceError("integrity_failure")
    verify_integrity(content, record.digest)
    return content


class DocumentIntegration:
    def __init__(self, repository: DocumentRepository, review_repository: ReviewRepository, *,
                 storage: PrivateDocumentStorage | None = None,
                 retention: DocumentRetentionPolicy | None = None):
        self.repository = repository
        self.reviews = DocumentReviewService(review_repository)
        self.storage = storage
        self.retention = retention

    def upload(self, token, patient_id, key, content, kind, media_type, predecessor) -> UploadReceipt:
        if self.storage is None or self.retention is None:
            raise DocumentServiceError("temporarily_unavailable")
        digest = upload_fingerprint(content, kind, media_type, predecessor)
        content_digest = sha256(content).hexdigest()
        with self.repository.transaction() as tx:
            scoped_actor(tx, token, patient_id)
            tx.lock_upload_scope(patient_id)
            actor = scoped_actor(tx, token, patient_id)
            scope = ReplayScope(patient_id, actor.actor_id, "upload", key)
            if replay := tx.replay(scope):
                result_id = replay.check(digest)
                current = scoped_record(tx, patient_id, result_id)
                require_active(current.document, datetime.now(timezone.utc))
                receipt = tx.upload_receipt(scope)
                if (receipt is None or receipt.record.document.patient_id != patient_id
                        or receipt.record.document.document_id != result_id):
                    raise DocumentServiceError("temporarily_unavailable")
                return receipt
            now = datetime.now(timezone.utc)
            duplicate = tx.duplicate(patient_id, kind, content_digest, predecessor)
            if duplicate is not None:
                require_document(duplicate.document, patient_id, duplicate.document.document_id)
                if (duplicate.kind, duplicate.digest, duplicate.supersedes_document_id) != (
                    kind, content_digest, predecessor,
                ):
                    raise DocumentServiceError("temporarily_unavailable")
                require_active(duplicate.document, now)
            elif predecessor is not None:
                previous = scoped_record(tx, patient_id, predecessor)
                if previous.kind != kind or not tx.is_latest_version(patient_id, predecessor):
                    raise DocumentServiceError("version_conflict")
            if duplicate is None:
                doc = Document(patient_id, uuid4(), expires_at=self.retention.expires_at(patient_id, kind, now))
                require_active(doc, now)
                reference = self.storage.stage(patient_id, doc.document_id, content, content_digest)
                record = DocumentRecord(doc, kind, media_type.strip().lower(), now, actor.actor_id,
                                        content_digest, reference, len(content), predecessor)
                receipt = UploadReceipt(202, record)
            else:
                receipt = UploadReceipt(200, duplicate)
            document_id = receipt.record.document.document_id
            tx.save_upload(scope, Replay(digest, document_id), receipt,
                           AuditRecord(patient_id, document_id, actor.actor_id, "document_upload", now),
                           new_document=duplicate is None)
            return receipt

    def status(self, token, patient_id, document_id) -> DocumentRecord:
        with self.repository.transaction() as tx:
            scoped_actor(tx, token, patient_id)
            return scoped_record(tx, patient_id, document_id)

    def original(self, token, patient_id, document_id) -> bytes:
        return self.original_with_type(token, patient_id, document_id)[1]

    def original_with_type(self, token, patient_id, document_id) -> tuple[str, bytes]:
        if self.storage is None:
            raise DocumentServiceError("temporarily_unavailable")
        with self.repository.transaction() as tx:
            scoped_actor(tx, token, patient_id)
            record = scoped_record(tx, patient_id, document_id)
            require_active(record.document, datetime.now(timezone.utc))
            if record.document.state not in {DocumentState.REVIEW_REQUIRED, DocumentState.REVIEWED}:
                raise DocumentServiceError("document_not_ready")
            content = verified_bytes(self.storage, record)
            require_active(record.document, datetime.now(timezone.utc))
            return record.media_type, content

    def candidates(self, token, patient_id, document_id, limit, cursor):
        with self.repository.transaction() as tx:
            scoped_actor(tx, token, patient_id)
            record = scoped_record(tx, patient_id, document_id)
            require_active(record.document, datetime.now(timezone.utc))
            if record.document.state not in {DocumentState.REVIEW_REQUIRED, DocumentState.REVIEWED}:
                raise DocumentServiceError("document_not_ready")
            rows, next_cursor = tx.candidate_page(patient_id, document_id, record.document.revision, limit, cursor)
            result = []
            for row in rows:
                if (row.patient_id, row.document_id) != (patient_id, document_id):
                    raise DocumentServiceError("not_found")
                review = None
                if row.latest_review_id is not None:
                    review = tx.review(patient_id, document_id, row.latest_review_id)
                    if review is None or (review.patient_id, review.document_id, review.candidate_id) != (
                        patient_id, document_id, row.candidate_id,
                    ):
                        raise DocumentServiceError("temporarily_unavailable")
                result.append((row, review))
            return result, next_cursor

    def review(self, token, patient_id, document_id, key, request: ReviewRequest) -> Review:
        return self.reviews.submit(session_token=token, patient_id=patient_id,
                                   document_id=document_id, request=request, idempotency_key=key)


PARSER_REJECTIONS = {
    "encrypted_pdf", "malformed_pdf", "suspicious_pdf", "format_mismatch",
    "unsupported_media_type", "payload_too_large", "pdf_resource_limit", "candidate_limit",
}
RETRYABLE_FAILURES = {"parser_timeout", "parser_failure", "parser_unavailable", "storage_unavailable"}


def queue_extraction(repository: ExtractionRepository, patient_id: str, document_id: UUID,
                     expected_revision: int) -> Document:
    """Trusted scheduler entry point after quarantine admission."""
    current = scoped_record(repository, patient_id, document_id).document
    now = datetime.now(timezone.utc)
    queued = transition_document(current, DocumentState.QUEUED, expected_revision, now=now)
    if not repository.enqueue(
        queued, AuditRecord(patient_id, document_id, "document_worker", "document_queued", now),
        expected_revision=expected_revision,
    ):
        raise DocumentServiceError("stale_document")
    return queued


def run_extraction(repository: ExtractionRepository, storage: PrivateDocumentStorage,
                   patient_id: str, document_id: UUID, *, enable_ocr: bool = False,
                   isolated: bool = False) -> ExtractionRun:
    """Background job entry point. Writes extraction results only."""
    run_id = uuid4()
    record = repository.claim(patient_id, document_id, run_id)
    doc = require_document(record.document if record else None, patient_id, document_id)
    assert record is not None
    require_active(doc, datetime.now(timezone.utc))
    if doc.state is not DocumentState.EXTRACTING:
        raise DocumentServiceError("document_not_ready")
    state = DocumentState.FAILED
    candidates = ()
    page_issues = ()
    pages = ()
    failure_code = None
    try:
        content = verified_bytes(storage, record)
        if record.media_type == "application/pdf":
            result = process_document(content, record.kind, record.media_type, enable_ocr=enable_ocr, isolated=isolated)
        else:
            result = process_photo(content, record.kind, record.media_type)
        pages = tuple(asdict(page) for page in result.pages)
        reported_ids = {match.strip() for page in result.pages for match in re.findall(
            r"(?im)^[ \t]*patient id[ \t]*:[ \t]*([^\r\n]+)", page.text
        )}
        conflict = bool(reported_ids - {patient_id})
        for row in result.candidates:
            if conflict:
                row["flags"].append("patient_identity_conflict")
                row["extraction_status"] = "needs_clarification"
        candidates = tuple(Candidate.from_extraction(doc, run_id, row) for row in result.candidates)
        page_issues = result.page_issues
        if candidates:
            state = DocumentState.REVIEW_REQUIRED
        else:
            failure_code = result.status
    except (DocumentError, DocumentServiceError) as error:
        failure_code = str(error)
        if failure_code in PARSER_REJECTIONS or failure_code == "integrity_failure":
            state = DocumentState.REJECTED
        elif failure_code not in RETRYABLE_FAILURES:
            failure_code = "processing_failed"
    except OSError:
        failure_code = "storage_unavailable"
    except Exception:
        failure_code = "processing_failed"
    now = datetime.now(timezone.utc)
    updated = transition_document(doc, state, doc.revision, now=now)
    run = ExtractionRun(run_id, patient_id, document_id, doc.revision, state.value, candidates, page_issues, pages)
    if not repository.finish(
        updated, run, AuditRecord(patient_id, document_id, "document_worker", "document_extraction", now),
        expected_revision=doc.revision, failure_code=failure_code, retryable=failure_code in RETRYABLE_FAILURES,
    ):
        raise DocumentServiceError("stale_document")
    return run
