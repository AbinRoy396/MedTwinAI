"""Internal PostgreSQL publication writer. No route or startup code wires it in."""

from contextlib import contextmanager
from datetime import datetime
import json
from uuid import UUID

from pydantic import TypeAdapter, ValidationError
from sqlalchemy.exc import SQLAlchemyError

from ai.digital_twin.medical_history import LAB_TYPES, chart_measurements
from ai.digital_twin.models import DigitalTwinTimeline, EventType

from .clinical_publication import HistoryLab, PublicationPlan, PublicationReceipt, prepare_publication
from .document_integration import AuditRecord
from .document_lifecycle import DocumentServiceError, require_active, require_document
from .document_postgres import PostgresDocumentRepository, PostgresDocumentTransaction
from .document_review import clinical_time, fingerprint
from .postgres_store import lock_workspace_scope

_TWIN = TypeAdapter(DigitalTwinTimeline)


class PublicationBlocked(DocumentServiceError):
    def __init__(self, plan: PublicationPlan):
        self.conflicts = plan.conflicts
        super().__init__("unresolved_publication_conflicts")


class PostgresPublicationSnapshot(PostgresDocumentTransaction):
    def publication_receipt(self, patient_id: str, event_id: UUID) -> PublicationReceipt | None:
        row = self.execute("""
            SELECT patient_id, event_id, fingerprint, published_at, review_id, event_revision, status
            FROM medtwin_publication_receipts WHERE patient_id = :patient AND event_id = :event
        """, patient=patient_id, event=event_id).one_or_none()
        return PublicationReceipt(*row) if row else None

    def history_labs(self, patient_id: str, code: str) -> tuple[HistoryLab, ...]:
        rows = self.execute("""
            SELECT e.event_id, e.payload, p.document_id, successor.event_id AS successor
            FROM medtwin_clinical_lab_events e
            JOIN medtwin_clinical_lab_provenance p USING (patient_id, event_id)
            LEFT JOIN medtwin_clinical_lab_events successor
              ON successor.patient_id = e.patient_id AND successor.corrects_event_id = e.event_id
            WHERE e.patient_id = :patient AND e.lab_code = :code
        """, patient=patient_id, code=code)
        history = [
            HistoryLab(patient_id, str(row.event_id), code, row.payload["finding"]["value"],
                       row.payload["finding"]["unit"], row.payload["effective"], row.document_id,
                       str(row.successor) if row.successor else None)
            for row in rows
        ]
        return tuple(history + self._legacy_labs(patient_id, code))

    def _legacy_labs(self, patient_id: str, code: str) -> list[HistoryLab]:
        raw = self.execute(
            "SELECT twin FROM medtwin_patients WHERE patient_id = :patient", patient=patient_id,
        ).scalar_one()
        if raw is None:
            return []
        try:
            timeline = _TWIN.validate_python(raw)
        except ValidationError:
            raise DocumentServiceError("clinical_history_unavailable") from None
        if timeline.patient.patient_id != patient_id:
            raise DocumentServiceError("clinical_history_unavailable")

        def effective(timestamp):
            if timestamp.utcoffset() is None:
                return None
            if not (timestamp.hour or timestamp.minute or timestamp.second or timestamp.microsecond):
                # Legacy import paths may have expanded a date-only value to midnight.
                return {"precision": "day", "value": timestamp.date().isoformat()}
            return {"precision": "instant", "value": timestamp.isoformat()}

        history = [
            HistoryLab(patient_id, f"legacy-measurement-{index}", code, vital.value,
                       vital.unit, effective(vital.measured_at))
            for index, vital in enumerate(chart_measurements(timeline))
            if vital.vital_type.value == code
        ]
        for entry in timeline.clinical_events:
            if entry.event_type is not EventType.LAB_RESULT:
                continue
            fields = entry.metadata
            name = fields.get("code") or fields.get("name") or fields.get("vital_type") or entry.title
            lab_code = name.strip().lower() if isinstance(name, str) else None
            if lab_code not in LAB_TYPES:
                raise DocumentServiceError("unmapped_legacy_lab")
            if lab_code == code:
                history.append(HistoryLab(patient_id, entry.event_id, code, fields.get("value"),
                                          fields.get("unit"), effective(entry.occurred_at)))
        return history


class PostgresClinicalPublication:
    def __init__(self, documents: PostgresDocumentRepository):
        self.documents = documents

    @contextmanager
    def snapshot(self):
        try:
            with self.documents.transaction() as tx:
                yield PostgresPublicationSnapshot(tx.connection, tx.cursor_key)
        except SQLAlchemyError:
            raise DocumentServiceError("publication_unavailable") from None

    def publish(self, session_token: str, plan: PublicationPlan) -> PublicationReceipt:
        """Commit an authorized laboratory event and return its receipt after commit."""
        request = plan.event
        try:
            patient_id = request["patient_id"]
            document_id = UUID(request["document_id"])
            review_id = UUID(request["review_id"])
            correction = request["corrects_event_id"]
            if not isinstance(patient_id, str) or not patient_id or (
                correction is not None and not isinstance(correction, str)
            ):
                raise ValueError
        except (KeyError, TypeError, ValueError, AttributeError):
            raise DocumentServiceError("invalid_publication_request") from None
        with self.snapshot() as tx:
            # Acquire in workspace order before session/assignment rows, as assignment writes do.
            lock_workspace_scope(tx.connection, True, patient_id)
            current = prepare_publication(tx, session_token, patient_id, document_id, review_id,
                                          corrects_event_id=correction)
            if (plan.event_id, plan.fingerprint, fingerprint(request)) != (
                current.event_id, current.fingerprint, current.fingerprint,
            ):
                raise DocumentServiceError("idempotency_conflict")
            if (plan.expected_document_revision, plan.expected_candidate_revision) != (
                current.expected_document_revision, current.expected_candidate_revision,
            ):
                raise DocumentServiceError("stale_revision")
            if any(conflict.blocking for conflict in current.conflicts):
                raise PublicationBlocked(current)
            receipt = current.existing_receipt or self._insert(tx, current, document_id, review_id)
            # Recheck expiry after any SQL wait. Row locks already fence role/session revocation.
            actor = tx.authenticate(session_token)
            if actor is None or actor.actor_id != current.event["reviewer_id"] or actor.role != "clinician_reviewer":
                raise DocumentServiceError("session_required")
            if not tx.assigned(actor.actor_id, patient_id):
                raise DocumentServiceError("not_found")
            doc = require_document(tx.document(patient_id, document_id), patient_id, document_id)
            require_active(doc, tx.execute("SELECT clock_timestamp()").scalar_one())
        return receipt

    @staticmethod
    def _insert(tx: PostgresPublicationSnapshot, plan: PublicationPlan,
                document_id: UUID, review_id: UUID) -> PublicationReceipt:
        event = plan.event
        patient_id = event["patient_id"]
        target = event["corrects_event_id"]
        prior_id, revision = None, 1
        if target is not None:
            try:
                prior_id = UUID(target)
            except ValueError:
                raise DocumentServiceError("unsupported_correction_target") from None
            prior_revision = tx.execute("""
                SELECT event_revision FROM medtwin_clinical_lab_events
                WHERE patient_id = :patient AND event_id = :target AND lab_code = :code
            """, patient=patient_id, target=prior_id, code=event["finding"]["code"]).scalar_one_or_none()
            if prior_revision is None:
                raise DocumentServiceError("unsupported_correction_target")
            revision = prior_revision + 1

        published_at = tx.execute("SELECT clock_timestamp()").scalar_one()
        params = {"patient": patient_id, "event": plan.event_id, "revision": revision, "at": published_at}
        payload = {**event, "publication_status": "published", "event_revision": revision,
                   "published_at": published_at.isoformat()}
        effective = clinical_time(event["effective"])
        instant = effective if isinstance(effective, datetime) else None
        tx.execute("""
            INSERT INTO medtwin_clinical_lab_events
            (patient_id, event_id, event_revision, lab_code, corrects_event_id, published_at,
             effective_day, effective_instant, payload)
            VALUES (:patient, :event, :revision, :code, :target, :at,
                    :day, :instant, CAST(:payload AS jsonb))
        """, **params, code=event["finding"]["code"], target=prior_id,
            day=None if instant else effective, instant=instant, payload=json.dumps(payload, allow_nan=False))
        tx.execute("""
            INSERT INTO medtwin_clinical_lab_provenance
            (patient_id, event_id, document_id, run_id, candidate_id, review_id)
            VALUES (:patient, :event, :doc, :run, :candidate, :review)
        """, patient=patient_id, event=plan.event_id, doc=document_id, run=UUID(event["run_id"]),
            candidate=UUID(event["candidate_id"]), review=review_id)
        tx.execute("""
            INSERT INTO medtwin_publication_receipts
            (patient_id, event_id, event_revision, published_at, review_id, fingerprint, status)
            VALUES (:patient, :event, :revision, :at, :review, :fingerprint, 'committed')
        """, **params, review=review_id, fingerprint=plan.fingerprint)
        tx.audit(AuditRecord(patient_id, document_id, event["reviewer_id"],
                             f"clinical_publication:{plan.event_id}", published_at), 201)
        return PublicationReceipt(patient_id, plan.event_id, plan.fingerprint, published_at, review_id, revision)
