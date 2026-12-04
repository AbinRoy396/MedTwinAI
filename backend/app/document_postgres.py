"""PostgreSQL document adapter. Schema provisioning belongs to the database owner."""

from contextlib import contextmanager
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from hmac import compare_digest, digest
import json
from uuid import UUID

from fastapi.encoders import jsonable_encoder
from sqlalchemy import text
from sqlalchemy.engine import Connection, Engine

from .document_integration import AuditRecord, DocumentRecord, ExtractionRun, UploadReceipt
from .document_lifecycle import Document, DocumentServiceError, DocumentState
from .document_review import Actor, Candidate, Decision, Replay, ReplayScope, Review
from .document_storage import PrivateFileStorage
from .workspace import session_digest


def _record(row) -> DocumentRecord:
    return DocumentRecord(
        Document(row.patient_id, row.document_id, DocumentState(row.state), row.revision, row.expires_at),
        row.kind, row.media_type, row.received_at, row.uploader_id, row.digest, row.blob_reference,
        row.byte_count, row.supersedes_document_id, row.failure_code, row.retryable,
    )


def _candidate(row) -> Candidate:
    return Candidate(row.patient_id, row.document_id, row.candidate_id, row.run_id,
                     row.extraction_json, row.revision, row.latest_review_id, row.terminal)


def _review(payload: dict) -> Review:
    values = dict(payload)
    for name in ("review_id", "document_id", "candidate_id", "run_id", "supersedes_review_id"):
        if values[name] is not None:
            values[name] = UUID(values[name])
    values["reviewed_at"] = datetime.fromisoformat(values["reviewed_at"])
    values["decision"] = Decision(values["decision"])
    return Review(**values)


def _encode(item) -> str:
    return json.dumps(jsonable_encoder(asdict(item)), allow_nan=False)


def _scope(scope: ReplayScope) -> dict:
    return {"patient": scope.patient_id, "actor": scope.actor_id, "operation": scope.operation, "key": scope.key}


class PostgresDocumentTransaction:
    def __init__(self, connection: Connection, cursor_key: bytes):
        self.connection = connection
        self.cursor_key = cursor_key

    def execute(self, statement, **params):
        return self.connection.execute(text(statement), params)

    def authenticate(self, session_token: str) -> Actor | None:
        row = self.execute("SELECT * FROM medtwin_lock_session(:digest)",
                           digest=session_digest(session_token)).one_or_none()
        return Actor(*row) if row else None

    def assigned(self, actor_id: str, patient_id: str) -> bool:
        return self.execute("SELECT medtwin_lock_assignment(:actor, :patient)",
                            actor=actor_id, patient=patient_id).scalar_one() is True

    def record(self, patient_id: str, document_id: UUID) -> DocumentRecord | None:
        # Read in the same transaction after acquiring the scoped lock.
        if self.execute("SELECT medtwin_lock_document(:patient, :doc)",
                        patient=patient_id, doc=document_id).scalar_one() is not True:
            return None
        row = self.execute("SELECT * FROM medtwin_documents WHERE patient_id = :patient AND document_id = :doc",
                           patient=patient_id, doc=document_id).one_or_none()
        if row and row.attachment_id is not None:
            active = self.execute("""
                SELECT 1 FROM medtwin_medical_files
                WHERE patient_id=:patient AND file_id=:doc AND review_state='awaiting_review'
                  AND expires_at > clock_timestamp()
            """, patient=patient_id, doc=document_id).scalar_one_or_none()
            if active is None:
                raise DocumentServiceError("document_not_ready")
        return _record(row) if row else None

    def document(self, patient_id: str, document_id: UUID) -> Document | None:
        record = self.record(patient_id, document_id)
        return record.document if record else None

    def lock_upload_scope(self, patient_id: str) -> None:
        self.execute("SELECT pg_advisory_xact_lock_shared(49172024)")
        self.execute("SELECT pg_advisory_xact_lock(49173, hashtext(:patient))", patient=patient_id)

    def duplicate(self, patient_id, kind, digest_hex, predecessor):
        row = self.execute("""
            SELECT * FROM medtwin_documents WHERE patient_id = :patient AND kind = :kind
              AND digest = :digest AND supersedes_document_id IS NOT DISTINCT FROM :previous FOR UPDATE
        """, patient=patient_id, kind=kind, digest=digest_hex, previous=predecessor).one_or_none()
        return _record(row) if row else None

    def is_latest_version(self, patient_id, document_id):
        return not self.execute("""
            SELECT EXISTS (SELECT 1 FROM medtwin_documents
            WHERE patient_id = :patient AND supersedes_document_id = :doc)
        """, patient=patient_id, doc=document_id).scalar_one()

    def _replay(self, scope: ReplayScope):
        return self.execute("""
            SELECT fingerprint, result_id, receipt FROM medtwin_document_replays
            WHERE patient_id = :patient AND actor_id = :actor AND operation = :operation AND replay_key = :key
        """, **_scope(scope)).one_or_none()

    def replay(self, scope: ReplayScope) -> Replay | None:
        self.execute("SELECT pg_advisory_xact_lock(49174, hashtext(:scope))",
                     scope=json.dumps([scope.patient_id, scope.actor_id, scope.operation, str(scope.key)]))
        row = self._replay(scope)
        return Replay(row.fingerprint, row.result_id) if row else None

    def upload_receipt(self, scope: ReplayScope) -> UploadReceipt | None:
        row = self._replay(scope)
        if row is None or row.receipt is None:
            return None
        payload = row.receipt
        record = dict(payload["record"])
        doc = dict(record.pop("document"))
        doc["document_id"] = UUID(doc["document_id"])
        doc["state"] = DocumentState(doc["state"])
        doc["expires_at"] = datetime.fromisoformat(doc["expires_at"]) if doc["expires_at"] else None
        record["received_at"] = datetime.fromisoformat(record["received_at"])
        if record["supersedes_document_id"]:
            record["supersedes_document_id"] = UUID(record["supersedes_document_id"])
        return UploadReceipt(payload["status_code"], DocumentRecord(Document(**doc), **record))

    def save_replay(self, scope: ReplayScope, replay: Replay, document_id: UUID, receipt=None):
        self.execute("""
            INSERT INTO medtwin_document_replays
            (patient_id, document_id, actor_id, operation, replay_key, fingerprint, result_id, receipt)
            VALUES (:patient, :doc, :actor, :operation, :key, :fingerprint, :result, CAST(:receipt AS jsonb))
        """, **_scope(scope), doc=document_id, fingerprint=replay.fingerprint,
            result=replay.result_id, receipt=receipt)

    def audit(self, record: AuditRecord, status: int):
        self.execute("""
            INSERT INTO medtwin_access_audit (occurred_at, username, action, patient_id, status)
            VALUES (:at, :actor, :action, :patient, :status)
        """, at=record.recorded_at, actor=record.actor_id, action=f"{record.action}:{record.document_id}",
            patient=record.patient_id, status=status)

    def save_upload(self, scope, replay, receipt, audit, *, new_document):
        record, doc = receipt.record, receipt.record.document
        if new_document:
            self.execute("""
                INSERT INTO medtwin_documents (patient_id, document_id, state, revision, expires_at,
                   kind, media_type, received_at, uploader_id, digest, blob_reference, byte_count, supersedes_document_id)
                VALUES (:patient, :doc, :state, :revision, :expires, :kind, :media, :received, :actor,
                        :digest, :blob, :size, :previous)
            """, patient=doc.patient_id, doc=doc.document_id, state=doc.state.value, revision=doc.revision,
                expires=doc.expires_at, kind=record.kind, media=record.media_type, received=record.received_at,
                actor=record.uploader_id, digest=record.digest, blob=record.blob_reference,
                size=record.byte_count, previous=record.supersedes_document_id)
        self.save_replay(scope, replay, doc.document_id, _encode(receipt))
        self.audit(audit, receipt.status_code)

    def candidate(self, patient_id, document_id, candidate_id):
        row = self.execute("""
            SELECT c.* FROM medtwin_document_candidates c JOIN medtwin_documents d USING (patient_id, document_id)
            WHERE patient_id = :patient AND document_id = :doc AND candidate_id = :candidate
              AND c.run_id = d.active_run
        """, patient=patient_id, doc=document_id, candidate=candidate_id).one_or_none()
        return _candidate(row) if row else None

    def review(self, patient_id, document_id, review_id):
        payload = self.execute("""
            SELECT payload FROM medtwin_document_reviews
            WHERE patient_id = :patient AND document_id = :doc AND review_id = :review
        """, patient=patient_id, doc=document_id, review=review_id).scalar_one_or_none()
        return _review(payload) if payload else None

    def has_other_open_candidates(self, candidate):
        return self.execute("""
            SELECT EXISTS (SELECT 1 FROM medtwin_document_candidates WHERE patient_id = :patient
              AND document_id = :doc AND run_id = :run AND candidate_id <> :candidate AND NOT terminal)
        """, patient=candidate.patient_id, doc=candidate.document_id,
            run=candidate.run_id, candidate=candidate.candidate_id).scalar_one()

    def candidate_page(self, patient_id, document_id, revision, limit, cursor):
        anchor = UUID(int=0)
        now = int(datetime.now(timezone.utc).timestamp())
        expires = now + 300
        scope = [patient_id, str(document_id), revision]
        if cursor:
            try:
                last, until, signature = cursor.split(".")
                anchor, expires = UUID(last), int(until)
                expected = self._sign_cursor(scope, anchor, expires)
                if not compare_digest(expected, signature):
                    raise ValueError
            except (ValueError, TypeError):
                raise DocumentServiceError("invalid_input") from None
            if expires <= now:
                raise DocumentServiceError("cursor_expired")
        rows = self.execute("""
            SELECT c.* FROM medtwin_document_candidates c JOIN medtwin_documents d USING (patient_id, document_id)
            WHERE patient_id = :patient AND document_id = :doc AND d.revision = :revision
              AND c.run_id = d.active_run AND candidate_id > :anchor ORDER BY candidate_id LIMIT :limit
        """, patient=patient_id, doc=document_id, revision=revision, anchor=anchor, limit=limit + 1).all()
        next_cursor = None
        if len(rows) > limit:
            last = rows[limit - 1].candidate_id
            next_cursor = f"{last}.{expires}.{self._sign_cursor(scope, last, expires)}"
        return tuple(map(_candidate, rows[:limit])), next_cursor

    def _sign_cursor(self, scope, anchor, expires):
        return digest(self.cursor_key, json.dumps([*scope, str(anchor), expires]).encode(), "sha256").hex()

    def commit_review(self, document, candidate, review, scope, replay, *,
                      expected_document_revision, expected_candidate_revision):
        keys = {"patient": document.patient_id, "doc": document.document_id, "run": candidate.run_id}
        if not self.execute("""
            UPDATE medtwin_documents SET state = :state, revision = :next
            WHERE patient_id = :patient AND document_id = :doc AND revision = :previous
              AND active_run = :run AND state = 'review_required'
              AND (expires_at IS NULL OR expires_at > clock_timestamp())
        """, **keys, state=document.state.value, next=document.revision,
            previous=expected_document_revision).rowcount:
            return False
        # Any conflict after the document update must escape and roll back the transaction.
        if not self.execute("""
            UPDATE medtwin_document_candidates SET revision = :next, terminal = :terminal, latest_review_id = :review
            WHERE patient_id = :patient AND document_id = :doc AND run_id = :run
              AND candidate_id = :candidate AND revision = :previous AND NOT terminal
        """, **keys, candidate=candidate.candidate_id, next=candidate.revision, terminal=candidate.terminal,
            review=review.review_id, previous=expected_candidate_revision).rowcount:
            raise DocumentServiceError("stale_revision")
        self.execute("""
            INSERT INTO medtwin_document_reviews (patient_id, document_id, run_id, candidate_id,
                reviewed_revision, review_id, payload)
            VALUES (:patient, :doc, :run, :candidate, :revision, :review, CAST(:payload AS jsonb))
        """, **keys, candidate=candidate.candidate_id, revision=review.reviewed_revision,
            review=review.review_id, payload=_encode(review))
        self.save_replay(scope, replay, document.document_id)
        self.audit(AuditRecord(document.patient_id, document.document_id, review.reviewer_id,
                               "document_review", review.reviewed_at), 201)
        return True


class PostgresDocumentRepository:
    def __init__(self, engine: Engine, cursor_key: bytes, *, max_attempts: int = 3, lease_seconds: int = 60):
        if (engine.dialect.name != "postgresql" or len(cursor_key) < 32
                or not 1 <= max_attempts <= 10 or lease_seconds < 30):
            raise ValueError("invalid_document_repository_configuration")
        self.engine = engine
        self.cursor_key = cursor_key
        self.max_attempts = max_attempts
        self.lease_seconds = lease_seconds

    @contextmanager
    def transaction(self):
        with self.engine.connect().execution_options(isolation_level="READ COMMITTED") as connection:
            with connection.begin():
                yield PostgresDocumentTransaction(connection, self.cursor_key)

    def record(self, patient_id, document_id):
        with self.transaction() as tx:
            return tx.record(patient_id, document_id)

    def pending_jobs(self, patient_id: str, limit: int = 20) -> tuple[Document, ...]:
        """Bounded patient-scoped discovery for a trusted scheduler. Claim with CAS afterwards."""
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("invalid_job_limit")
        with self.transaction() as tx:
            rows = tx.execute("""
                SELECT * FROM medtwin_documents
                WHERE patient_id = :patient AND (expires_at IS NULL OR expires_at > clock_timestamp())
                  AND (state IN ('quarantined', 'queued')
                       OR (state = 'failed' AND retryable)
                       OR (state = 'extracting' AND lease_until <= clock_timestamp()))
                ORDER BY received_at, document_id LIMIT :limit
            """, patient=patient_id, limit=limit)
            return tuple(_record(row).document for row in rows)

    def enqueue(self, document, audit, *, expected_revision):
        with self.transaction() as tx:
            return self.enqueue_transaction(tx, document.patient_id, document.document_id, expected_revision, audit)

    def enqueue_transaction(self, tx, patient, doc, revision, audit):
        changed = tx.execute("""
            UPDATE medtwin_documents SET state = 'queued', revision = revision + 1
            WHERE patient_id = :patient AND document_id = :doc AND state = 'quarantined'
              AND revision = :revision AND (expires_at IS NULL OR expires_at > clock_timestamp())
              AND attempts < :maximum
        """, patient=patient, doc=doc, revision=revision, maximum=self.max_attempts).rowcount
        if changed:
            tx.audit(audit, 202)
        return bool(changed)

    def claim(self, patient_id, document_id, run_id):
        with self.transaction() as tx:
            tx.execute("SELECT pg_advisory_xact_lock(49172025)")
            if tx.execute("""
                SELECT count(*) FROM medtwin_documents
                WHERE state='extracting' AND lease_until > clock_timestamp()
            """).scalar_one() >= 4:
                return None
            record = tx.record(patient_id, document_id)
            if record is None:
                return None
            row = tx.execute("""
                UPDATE medtwin_documents SET state = 'extracting', revision = revision + 1, active_run = :run,
                    attempts = attempts + 1, lease_until = clock_timestamp() + :lease * interval '1 second'
                WHERE patient_id = :patient AND document_id = :doc AND state = 'queued'
                  AND (expires_at IS NULL OR expires_at > clock_timestamp()) AND attempts < :maximum
                RETURNING *
            """, patient=patient_id, doc=document_id, run=run_id,
                lease=self.lease_seconds, maximum=self.max_attempts).one_or_none()
            if row is None:
                return None
            tx.execute("""
                INSERT INTO medtwin_document_runs (patient_id, document_id, run_id, result)
                VALUES (:patient, :doc, :run, 'extracting')
            """, patient=patient_id, doc=document_id, run=run_id)
            tx.audit(AuditRecord(patient_id, document_id, "document_worker", "document_claimed",
                                 datetime.now(timezone.utc)), 202)
            return _record(row)

    def finish(self, document: Document, run: ExtractionRun, audit: AuditRecord,
               *, expected_revision: int, failure_code: str | None, retryable: bool) -> bool:
        with self.transaction() as tx:
            tx.record(document.patient_id, document.document_id)
            keys = {"patient": document.patient_id, "doc": document.document_id, "run": run.run_id}
            changed = tx.execute("""
                UPDATE medtwin_documents SET state = :state, revision = :next, lease_until = NULL,
                    failure_code = :failure, retryable = :retryable AND attempts < :maximum
                WHERE patient_id = :patient AND document_id = :doc AND state = 'extracting'
                  AND revision = :revision AND active_run = :run AND lease_until > clock_timestamp()
                  AND (expires_at IS NULL OR expires_at > clock_timestamp())
            """, **keys, state=document.state.value, next=document.revision, revision=expected_revision,
                failure=failure_code, retryable=retryable, maximum=self.max_attempts).rowcount
            if not changed:
                return False
            self._finish_run(tx, keys, run.result, failure_code, run.page_issues, run.pages)
            for row in run.candidates:
                if (row.patient_id, row.document_id, row.run_id) != (document.patient_id, document.document_id, run.run_id):
                    raise DocumentServiceError("invalid_candidate_scope")
                tx.execute("""
                    INSERT INTO medtwin_document_candidates
                    (patient_id, document_id, run_id, candidate_id, extraction_json, revision)
                    VALUES (:patient, :doc, :run, :candidate, :extraction, :revision)
                """, **keys, candidate=row.candidate_id, extraction=row.extraction_json, revision=row.revision)
            tx.audit(audit, 200 if run.candidates else 422)
            return True

    @staticmethod
    def _finish_run(tx, keys, result, failure, issues=(), pages=()):
        if not tx.execute("""
            UPDATE medtwin_document_runs SET result = :result, failure_code = :failure,
                page_issues = CAST(:issues AS jsonb), extracted_pages = CAST(:pages AS jsonb), finished_at = clock_timestamp()
            WHERE patient_id = :patient AND document_id = :doc AND run_id = :run AND result = 'extracting'
        """, **keys, result=result, failure=failure, issues=json.dumps(issues), pages=json.dumps(pages)).rowcount:
            raise DocumentServiceError("stale_document")

    def recover(self, patient_id: str, document_id: UUID) -> bool:
        """Return interrupted jobs to quarantine, or fail them after the retry budget."""
        with self.transaction() as tx:
            row = tx.execute("""
                UPDATE medtwin_documents SET state = CASE WHEN attempts < :maximum THEN 'quarantined' ELSE 'failed' END,
                    retryable = attempts < :maximum, failure_code = 'processing_failed',
                    lease_until = NULL, revision = revision + 1
                WHERE patient_id = :patient AND document_id = :doc AND state = 'extracting'
                  AND lease_until <= clock_timestamp() AND (expires_at IS NULL OR expires_at > clock_timestamp())
                RETURNING active_run
            """, patient=patient_id, doc=document_id, maximum=self.max_attempts).one_or_none()
            if row is None:
                return False
            self._finish_run(tx, {"patient": patient_id, "doc": document_id, "run": row.active_run},
                             "failed", "processing_failed")
            tx.audit(AuditRecord(patient_id, document_id, "document_worker", "document_recovered",
                                 datetime.now(timezone.utc)), 202)
            return True

    def retry(self, patient_id: str, document_id: UUID, expected_revision: int) -> bool:
        with self.transaction() as tx:
            changed = tx.execute("""
                UPDATE medtwin_documents SET state = 'quarantined', revision = revision + 1
                WHERE patient_id = :patient AND document_id = :doc AND state = 'failed' AND retryable
                  AND revision = :revision AND attempts < :maximum
                  AND (expires_at IS NULL OR expires_at > clock_timestamp())
            """, patient=patient_id, doc=document_id, revision=expected_revision, maximum=self.max_attempts).rowcount
            if changed:
                tx.audit(AuditRecord(patient_id, document_id, "document_worker", "document_retry",
                                     datetime.now(timezone.utc)), 202)
            return bool(changed)

    def expire(self, patient_id: str, document_id: UUID, storage: PrivateFileStorage) -> bool:
        """Record expiration before purge, and safely retry purge after interruption."""
        with self.transaction() as tx:
            row = tx.execute("""
                SELECT * FROM medtwin_documents WHERE patient_id = :patient AND document_id = :doc
                    AND expires_at <= clock_timestamp() AND purged_at IS NULL FOR UPDATE
            """, patient=patient_id, doc=document_id).one_or_none()
            if row is None:
                return False
            if row.state != "expired":
                tx.execute("""
                    UPDATE medtwin_documents SET state = 'expired', revision = revision + 1, lease_until = NULL
                    WHERE patient_id = :patient AND document_id = :doc
                """, patient=patient_id, doc=document_id)
                if row.state == "extracting":
                    self._finish_run(tx, {"patient": patient_id, "doc": document_id, "run": row.active_run},
                                     "expired", None)
                tx.execute("""
                    UPDATE medtwin_document_runs SET extracted_pages = '[]'::jsonb
                    WHERE patient_id = :patient AND document_id = :doc
                """, patient=patient_id, doc=document_id)
                tx.audit(AuditRecord(patient_id, document_id, "document_worker", "document_expired",
                                     datetime.now(timezone.utc)), 200)
        with self.transaction() as tx:
            record = tx.execute("""
                SELECT blob_reference, attachment_id FROM medtwin_documents WHERE patient_id = :patient AND document_id = :doc
                    AND state = 'expired' AND purged_at IS NULL FOR UPDATE
            """, patient=patient_id, doc=document_id).one_or_none()
            if record is None:
                return False
            if record.attachment_id is None:
                storage.purge(patient_id, document_id, record.blob_reference)
            tx.execute("""
                UPDATE medtwin_documents SET purged_at = clock_timestamp()
                WHERE patient_id = :patient AND document_id = :doc
            """, patient=patient_id, doc=document_id)
            tx.audit(AuditRecord(patient_id, document_id, "document_worker", "document_purged",
                                 datetime.now(timezone.utc)), 200)
            return True

    def reconcile_storage(self, storage: PrivateFileStorage, *, grace: timedelta = timedelta(hours=1)) -> int:
        """Run offline or as scoped maintenance, serialized against staging transactions."""
        if grace < timedelta(minutes=5):
            raise ValueError("invalid_orphan_grace")
        with self.transaction() as tx:
            tx.execute("SELECT pg_advisory_xact_lock(49172024)")
            names = set(tx.execute("""
                SELECT split_part(blob_reference, '.', 1) FROM medtwin_documents WHERE purged_at IS NULL
                UNION SELECT split_part(blob_reference, '.', 1) FROM medtwin_medical_files
            """).scalars())
            removed = storage.reconcile_orphans(names, datetime.now(timezone.utc) - grace)
            if removed:
                tx.execute("""
                    INSERT INTO medtwin_access_audit (username, action, status)
                    VALUES ('document_worker', 'document_orphan_cleanup', 200)
                """)
            return removed
