"""Explicitly mounted only by isolated extraction and publication integration apps."""

from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request

from . import workspace
from .clinical_publication import ClinicalPublicationPreparation, PublicationReceipt
from .document_integration import AuditRecord, scoped_actor, scoped_record
from .document_lifecycle import DocumentServiceError, DocumentState, require_active
from .document_routes import CandidateOutput, DocumentOutput, DocumentRoute, candidate_output, document_output


ATTACHMENT_KINDS = {
    "lab_report": "lab_report", "prescription": "prescription",
    "radiology_report": "radiology_report", "other_document": "clinical_note",
}


class PostgresDocumentExtraction:
    def __init__(self, repository):
        self.repository = repository

    def request(self, token, patient, doc, *, attachment=False):
        with self.repository.transaction() as tx:
            actor = scoped_actor(tx, token, patient)
            tx.lock_upload_scope(patient)
            if attachment:
                self._link(tx, patient, doc)
            row = scoped_record(tx, patient, doc)
            now = datetime.now(timezone.utc)
            require_active(row.document, now)
            if row.document.state is DocumentState.QUARANTINED:
                if not self.repository.enqueue_transaction(
                    tx, patient, doc, row.document.revision,
                    AuditRecord(patient, doc, actor.actor_id, "document_extraction_requested", now),
                ):
                    raise DocumentServiceError("stale_document")
                row = scoped_record(tx, patient, doc)
            return document_output(row)

    @staticmethod
    def _link(tx, patient, file_id):
        tx.execute("SELECT medtwin_lock_document(:patient, :doc)", patient=patient, doc=file_id)
        row = tx.execute("""
            SELECT category, mime, review_state, expires_at FROM medtwin_medical_files
            WHERE patient_id=:patient AND file_id=:doc FOR SHARE
        """, patient=patient, doc=file_id).one_or_none()
        if row is None:
            raise DocumentServiceError("not_found")
        if row.expires_at <= datetime.now(timezone.utc):
            raise DocumentServiceError("document_expired")
        if row.review_state != "awaiting_review":
            raise DocumentServiceError("study_metadata_conflict")
        kind = ATTACHMENT_KINDS.get(row.category)
        if kind is None or row.mime not in {"image/jpeg", "image/png"}:
            raise DocumentServiceError("unsupported_media_type")
        tx.execute("""
            INSERT INTO medtwin_documents (patient_id, document_id, attachment_id, state, revision,
                expires_at, kind, media_type, received_at, uploader_id, digest, blob_reference, byte_count)
            SELECT patient_id, file_id, file_id, 'quarantined', 1, expires_at, :kind,
                mime, uploaded_at, uploader_id, digest, blob_reference, byte_count
            FROM medtwin_medical_files WHERE patient_id=:patient AND file_id=:doc
            ON CONFLICT (patient_id, document_id) DO NOTHING
        """, patient=patient, doc=file_id, kind=kind)

    def read(self, token, patient, doc, *, candidate=None):
        with self.repository.transaction() as tx:
            actor = scoped_actor(tx, token, patient)
            record = scoped_record(tx, patient, doc)
            now = datetime.now(timezone.utc)
            require_active(record.document, now)
            if candidate is None:
                result = tx.execute("""
                    SELECT r.run_id, r.result, r.page_issues, r.extracted_pages
                    FROM medtwin_documents d
                    JOIN medtwin_document_runs r ON (r.patient_id, r.document_id, r.run_id) =
                                                     (d.patient_id, d.document_id, d.active_run)
                    WHERE d.patient_id=:patient AND d.document_id=:doc AND r.finished_at IS NOT NULL
                """, patient=patient, doc=doc).mappings().one_or_none()
                if result is None:
                    raise DocumentServiceError("document_not_ready")
                tx.audit(AuditRecord(patient, doc, actor.actor_id, "document_raw_text_read", now), 200)
                return dict(result)
            row = tx.candidate(patient, doc, candidate)
            if row is None:
                raise DocumentServiceError("not_found")
            review = tx.review(patient, doc, row.latest_review_id) if row.latest_review_id else None
            return candidate_output(row, review)


def build_document_extraction_router(service: PostgresDocumentExtraction, *, publisher=None) -> APIRouter:
    router = APIRouter(route_class=DocumentRoute, dependencies=[Depends(workspace.authorize)],
                       tags=["isolated document extraction"])
    documents = workspace.DOCUMENT_PREFIX
    attachments = workspace.MEDICAL_FILE_PREFIX

    @router.post(documents + "/{document_id}/extraction", status_code=202, response_model=DocumentOutput)
    def queue(request: Request, patient_id: str, document_id: UUID):
        return service.request(request.cookies.get(workspace.COOKIE), patient_id, document_id)

    @router.post(attachments + "/{file_id}/extraction", status_code=202, response_model=DocumentOutput)
    def queue_photo(request: Request, patient_id: str, file_id: UUID):
        return service.request(request.cookies.get(workspace.COOKIE), patient_id, file_id, attachment=True)

    @router.get(documents + "/{document_id}/extraction/text")
    def text(request: Request, patient_id: str, document_id: UUID):
        result = service.read(request.cookies.get(workspace.COOKIE), patient_id, document_id)
        request.state.audit_in_mutation = True
        return result

    @router.get(documents + "/{document_id}/candidates/{candidate_id}", response_model=CandidateOutput)
    def candidate(request: Request, patient_id: str, document_id: UUID, candidate_id: UUID):
        return service.read(request.cookies.get(workspace.COOKIE), patient_id, document_id, candidate=candidate_id)

    if publisher is not None:
        planner = ClinicalPublicationPreparation(publisher)

        @router.post(documents + "/{document_id}/reviews/{review_id}/publication", response_model=PublicationReceipt)
        def publish(request: Request, patient_id: str, document_id: UUID, review_id: UUID,
                    corrects_event_id: str | None = Query(None, max_length=128)):
            token = request.cookies.get(workspace.COOKIE)
            plan = planner.prepare(token, patient_id, document_id, review_id, corrects_event_id=corrects_event_id)
            receipt = publisher.publish(token, plan)
            request.state.audit_in_mutation = True
            return receipt

    return router
