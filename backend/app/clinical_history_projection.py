"""Internal PostgreSQL read model for committed laboratory history and Twin inputs."""

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from hmac import compare_digest, digest
import json
import math
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError

from .clinical_publication import (
    PublicationPlan, PublicationReceipt, digital_twin_observation, observation_conflicts, verified_proposal,
)
from .clinical_publication_postgres import PostgresPublicationSnapshot
from .document_integration import scoped_actor
from .document_lifecycle import Document, DocumentServiceError
from .document_postgres import PostgresDocumentRepository, _review
from .document_review import Candidate, clinical_time, fingerprint
from .longitudinal_state import LongitudinalState, build_longitudinal_state
from .longitudinal_trends import TrendSummary, summarize_trends
from .postgres_store import lock_workspace_scope

_ORDER = "COALESCE(e.effective_instant, e.effective_day::timestamp AT TIME ZONE 'UTC', 'infinity'::timestamptz)"
_ANCHOR_ORDER = _ORDER.replace("e.", "anchor.")
_RECORDS = """
    SELECT e.*, p.document_id, p.run_id, p.candidate_id, p.review_id,
           r.fingerprint, r.status, review.payload AS review_payload,
           review.reviewed_revision AS source_revision, candidate.extraction_json
    FROM medtwin_clinical_lab_events e
    JOIN medtwin_clinical_lab_provenance p USING (patient_id, event_id)
    JOIN medtwin_publication_receipts r USING (patient_id, event_id, review_id, event_revision, published_at)
    JOIN medtwin_document_reviews review USING (patient_id, document_id, run_id, candidate_id, review_id)
    JOIN medtwin_document_candidates candidate USING (patient_id, document_id, run_id, candidate_id)
    WHERE e.patient_id = :patient AND e.publication_seq <= :watermark AND r.status = 'committed'
"""
_PAGE_SCAN_LIMIT = 1000
_TWIN_SNAPSHOT_LIMIT = 4096


@dataclass(frozen=True)
class HistoryPage:
    items: tuple[dict, ...]
    next_cursor: str | None


def correction_reference_kind(reference: str | None) -> str:
    """A UUID is a possible ledger reference, never proof of a legacy match."""
    if reference is None:
        return "root"
    try:
        UUID(reference)
    except (ValueError, TypeError, AttributeError):
        return "unresolved_legacy"
    return "ledger"


def _validated(row) -> tuple[PublicationPlan, PublicationReceipt] | None:
    """Rebuild accepted evidence and verify the persisted event and receipt."""
    try:
        review = _review(row.review_payload)
        if (review.patient_id, review.document_id, review.run_id, review.candidate_id, review.review_id) != (
            row.patient_id, row.document_id, row.run_id, row.candidate_id, row.review_id,
        ) or review.reviewed_revision != row.source_revision:
            return None
        # The historical accepted revision is independent of today's document state.
        candidate = Candidate(row.patient_id, row.document_id, row.candidate_id, row.run_id,
                              row.extraction_json, review.reviewed_revision + 1, row.review_id, True)
        published = dict(row.payload)
        if (published.pop("publication_status") != "published"
                or published.pop("event_revision") != row.event_revision
                or datetime.fromisoformat(published.pop("published_at")) != row.published_at):
            return None
        published["publication_status"] = "proposed"
        requested_target = published.get("corrects_event_id")
        if row.corrects_event_id is not None:
            if requested_target != str(row.corrects_event_id):
                return None
        elif correction_reference_kind(requested_target) == "ledger":
            return None
        proposal = verified_proposal(Document(row.patient_id, row.document_id), candidate, review,
                                     corrects_event_id=requested_target)
        if any(str(UUID(anchor["anchor_id"])) != anchor["anchor_id"] for anchor in proposal["source_anchors"]):
            return None
        effective = clinical_time(proposal["effective"])
        instant = effective if isinstance(effective, datetime) else None
        if (proposal != published or str(row.event_id) != proposal["event_id"]
                or row.lab_code != proposal["finding"]["code"] or row.effective_instant != instant
                or row.effective_day != (None if instant else effective)
                or row.fingerprint != fingerprint(proposal)):
            return None
        receipt = PublicationReceipt(row.patient_id, row.event_id, row.fingerprint, row.published_at,
                                     row.review_id, row.event_revision, row.status)
        return PublicationPlan(row.event_id, row.fingerprint, 0, candidate.revision, proposal), receipt
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def _finding_fields(finding: dict | None, context: dict | None = None) -> dict | None:
    if finding is None:
        return None
    value, unit = finding.get("value"), finding.get("unit")
    try:
        effective = finding.get("effective") if clinical_time(finding.get("effective")) is not None else None
    except DocumentServiceError:
        effective = None
    return {
        "value": value if type(value) in (int, float) and abs(value) <= 1e30 and math.isfinite(value) else None,
        "unit": unit if isinstance(unit, str) and len(unit) <= 80 else None,
        "effective": effective,
        **({"context": context} if context else {}),
    }


def _projection(plan: PublicationPlan, receipt: PublicationReceipt, status: str,
                successor: UUID | None) -> dict:
    event = plan.event
    evidence = event.get("source_evidence", {})
    context = {key: value for key in ("specimen", "collection_timing", "method")
               if isinstance(value := evidence.get(key), str) and 0 < len(value) <= 160}
    return {
        "patient_id": receipt.patient_id, "event_id": str(receipt.event_id),
        # The receipt's stable key is patient_id plus event_id.
        "receipt_id": str(receipt.event_id), "event_revision": receipt.event_revision,
        "receipt_status": receipt.status, "publication_status": "published",
        "document_id": event["document_id"], "candidate_id": event["candidate_id"],
        "review_id": event["review_id"], "reviewer_id": event["reviewer_id"], "run_id": event["run_id"],
        "verification_status": event["verification_status"], "published_at": receipt.published_at.isoformat(),
        "code": event["finding"]["code"], "finding": _finding_fields(event["finding"], context),
        "original": _finding_fields(event["original"], context), "corrected": _finding_fields(event["corrected"], context),
        "quality_flags": event["quality_flags"], "parser_version": event["parser_version"],
        "source_anchors": [{"page": anchor["page"], "anchor_id": anchor["anchor_id"]}
                           for anchor in event["source_anchors"]],
        "corrects_event_id": event["corrects_event_id"] if status != "unresolved_legacy" else None,
        "superseded_by": str(successor) if successor else None, "correction_status": status,
    }


class _Reader:
    def __init__(self, tx, patient_id, watermark):
        self.tx = tx
        self.scope = {"patient": patient_id, "watermark": watermark}
        self.cache = {}

    def event(self, event_id):
        if event_id not in self.cache:
            row = self.tx.execute(_RECORDS + " AND e.event_id = :event", **self.scope,
                                  event=event_id).one_or_none()
            self.cache[event_id] = (row, _validated(row)) if row is not None else (None, None)
        return self.cache[event_id]

    def lineage(self, row, plan):
        if correction_reference_kind(plan.event["corrects_event_id"]) == "unresolved_legacy":
            return "unresolved_legacy"
        current = row
        for _ in range(256):
            if current.corrects_event_id is None:
                return "root" if current.event_id == row.event_id else "linked"
            prior, verified = self.event(current.corrects_event_id)
            if (verified is None or prior.lab_code != current.lab_code
                    or prior.publication_seq >= current.publication_seq
                    or prior.event_revision + 1 != current.event_revision
                    or correction_reference_kind(verified[0].event["corrects_event_id"]) == "unresolved_legacy"):
                return "unresolved"
            current = prior
        return "unresolved"

    def successor(self, event_id):
        # Include incomplete successors in the suppression decision so an invalid
        # correction cannot silently make its predecessor eligible for the Twin.
        target = self.tx.execute("""
            SELECT event_id FROM medtwin_clinical_lab_events
            WHERE patient_id = :patient AND publication_seq <= :watermark AND corrects_event_id = :event
        """, **self.scope, event=event_id).scalar_one_or_none()
        return target

    def rows_after(self, anchor, limit):
        query = _RECORDS
        if anchor is not None:
            query += f"""
                AND ({_ORDER}, e.event_id) > (
                    SELECT {_ANCHOR_ORDER}, anchor.event_id FROM medtwin_clinical_lab_events anchor
                    WHERE anchor.patient_id = :patient AND anchor.event_id = :anchor
                      AND anchor.publication_seq <= :watermark
                )
            """
        return self.tx.execute(query + f" ORDER BY {_ORDER}, e.event_id LIMIT :limit",
                               **self.scope, anchor=anchor, limit=limit).all()

    def project(self, row, plan, receipt):
        successor = self.successor(row.event_id)
        status = self.lineage(row, plan)
        if successor is not None:
            next_row, next_accepted = self.event(successor)
            if next_accepted is None or self.lineage(next_row, next_accepted[0]) != "linked":
                status, successor = "unresolved", None
        return _projection(plan, receipt, status, successor)

    def eligible(self, event_ids):
        history_by_code = {}
        for event_id in dict.fromkeys(event_ids):
            row, accepted = self.event(event_id)
            if accepted is None or self.successor(event_id) is not None:
                continue
            plan, receipt = accepted
            status = self.lineage(row, plan)
            if status not in {"root", "linked"} or digital_twin_observation(plan, receipt) is None:
                continue
            code = plan.event["finding"]["code"]
            if code not in history_by_code:
                try:
                    history_by_code[code] = self.tx.history_labs(self.scope["patient"], code)
                except (KeyError, TypeError, ValueError):
                    history_by_code[code] = None
            history = history_by_code[code]
            if history is not None and not observation_conflicts(
                {**plan.event, "corrects_event_id": None},
                tuple(item for item in history if item.event_id != str(event_id)),
            ):
                yield _projection(plan, receipt, status, None)


class PostgresClinicalHistoryProjection:
    """Read-only service. Existing routes and the Digital Twin never call it."""

    def __init__(self, documents: PostgresDocumentRepository):
        self.documents = documents

    @contextmanager
    def _read(self, session_token, patient_id):
        if not isinstance(patient_id, str) or not patient_id:
            raise DocumentServiceError("not_found")
        try:
            with self.documents.transaction() as document_tx:
                tx = PostgresPublicationSnapshot(document_tx.connection, document_tx.cursor_key)
                lock_workspace_scope(tx.connection, False, patient_id)
                scoped_actor(tx, session_token, patient_id)
                yield tx
                scoped_actor(tx, session_token, patient_id)
        except SQLAlchemyError:
            raise DocumentServiceError("history_unavailable") from None

    @staticmethod
    def _watermark(tx, patient_id):
        return tx.execute("""
            SELECT COALESCE(max(publication_seq), 0) FROM medtwin_clinical_lab_events
            WHERE patient_id = :patient
        """, patient=patient_id).scalar_one()

    @staticmethod
    def _sign(tx, patient_id, body):
        return digest(tx.cursor_key, json.dumps(["clinical-history-v1", patient_id, body]).encode(), "sha256").hex()

    def _cursor(self, tx, patient_id, cursor):
        now = tx.execute("SELECT clock_timestamp()").scalar_one()
        if cursor is None:
            return self._watermark(tx, patient_id), None, int((now + timedelta(minutes=5)).timestamp())
        try:
            if len(cursor) > 160:
                raise ValueError
            body, signature = cursor.rsplit(".", 1)
            if not compare_digest(self._sign(tx, patient_id, body), signature):
                raise ValueError
            last, watermark, expires = body.split(".")
            anchor, watermark, expires = UUID(last), int(watermark), int(expires)
            if not 0 <= watermark < 2**63:
                raise ValueError
        except (TypeError, ValueError, AttributeError):
            raise DocumentServiceError("invalid_cursor") from None
        if expires <= now.timestamp():
            raise DocumentServiceError("cursor_expired")
        found = tx.execute("""
            SELECT 1 FROM medtwin_clinical_lab_events WHERE patient_id = :patient
                AND event_id = :anchor AND publication_seq <= :watermark
        """, patient=patient_id, anchor=anchor, watermark=watermark).scalar_one_or_none()
        if found is None:
            raise DocumentServiceError("cursor_expired")
        return watermark, anchor, expires

    def page(self, session_token: str, patient_id: str, limit: int = 50, cursor: str | None = None) -> HistoryPage:
        if type(limit) is not int or not 1 <= limit <= 100:
            raise DocumentServiceError("invalid_input")
        with self._read(session_token, patient_id) as tx:
            watermark, anchor, expires = self._cursor(tx, patient_id, cursor)
            reader = _Reader(tx, patient_id, watermark)
            items = []
            for _ in range(0, _PAGE_SCAN_LIMIT, 100):
                rows = reader.rows_after(anchor, 100)
                for row in rows:
                    accepted = _validated(row)
                    if accepted is not None:
                        if len(items) == limit:
                            return HistoryPage(tuple(items), self._next(tx, patient_id, anchor, watermark, expires))
                        plan, receipt = accepted
                        items.append(reader.project(row, plan, receipt))
                    anchor = row.event_id
                if len(rows) < 100:
                    return HistoryPage(tuple(items), None)
            return HistoryPage(tuple(items), self._next(tx, patient_id, anchor, watermark, expires))

    def _next(self, tx, patient_id, anchor, watermark, expires):
        body = f"{anchor}.{watermark}.{expires}"
        return f"{body}.{self._sign(tx, patient_id, body)}"

    def current_twin_candidates(self, session_token: str, patient_id: str,
                                event_ids: tuple[UUID, ...]) -> tuple[dict, ...]:
        if len(event_ids) > 100 or not all(isinstance(event_id, UUID) for event_id in event_ids):
            raise DocumentServiceError("invalid_input")
        with self._read(session_token, patient_id) as tx:
            reader = _Reader(tx, patient_id, self._watermark(tx, patient_id))
            return tuple(reader.eligible(event_ids))

    def load_longitudinal_state(self, session_token: str, patient_id: str, *,
                                page_size: int = 100) -> LongitudinalState:
        """Read every page and current eligibility under one authorized patient lock."""
        if type(page_size) is not int or not 1 <= page_size <= 100:
            raise DocumentServiceError("invalid_input")
        with self._read(session_token, patient_id) as tx:
            return self._state_from_snapshot(tx, patient_id, page_size=page_size)

    def _state_from_snapshot(self, tx, patient_id: str, *, page_size: int) -> LongitudinalState:
        """Use the caller's authorized transaction and publication watermark."""
        reader = _Reader(tx, patient_id, self._watermark(tx, patient_id))
        entries, event_ids = [], []
        anchor, scanned = None, 0
        while True:
            rows = reader.rows_after(anchor, page_size)
            scanned += len(rows)
            if scanned > _TWIN_SNAPSHOT_LIMIT:
                raise DocumentServiceError("snapshot_limit_exceeded")
            for row in rows:
                accepted = _validated(row)
                reader.cache[row.event_id] = (row, accepted)
                if accepted is not None:
                    entries.append(reader.project(row, *accepted))
                    event_ids.append(row.event_id)
                anchor = row.event_id
            if len(rows) < page_size:
                break
        eligible = tuple(row["event_id"] for row in reader.eligible(event_ids))
        return build_longitudinal_state(patient_id, entries, eligible_event_ids=eligible)

    def load_trend_summary(self, session_token: str, patient_id: str, *,
                           page_size: int = 100) -> TrendSummary:
        """Reuse the existing authorized snapshot. No live route calls this service."""
        return summarize_trends(patient_id, self.load_longitudinal_state(
            session_token, patient_id, page_size=page_size,
        ))

    def load_disease_risk_readiness(self, session_token: str, patient_id: str, model_id: str, *,
                                    page_size: int = 100):
        """Assess readiness under the existing authorized, patient-scoped read path."""
        from .disease_risk_readiness import assess_model_readiness

        state = self.load_longitudinal_state(session_token, patient_id, page_size=page_size)
        return assess_model_readiness(patient_id, state, model_id)
