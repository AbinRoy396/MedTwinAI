"""Feature-disabled HTTP integration for the document workflow."""

from datetime import datetime, timezone
import json
import os
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, FastAPI, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.exceptions import HTTPException
from starlette.formparsers import MultiPartException, MultiPartParser
from starlette.responses import JSONResponse, Response

from ai.ehr.document_processing import MAX_DOCUMENT_BYTES, PDF_MEDIA_TYPE
from . import workspace
from .document_integration import DocumentIntegration, DocumentRecord
from .document_lifecycle import DocumentServiceError, DocumentState
from .document_review import Candidate, Decision, Review, ReviewRequest

FEATURE_FLAG = "MEDTWIN_DOCUMENT_API"
Kind = Literal["lab_report", "prescription", "discharge_summary", "radiology_report", "clinical_note"]
Failure = Literal[
    "encrypted_pdf", "malformed_pdf", "suspicious_pdf", "format_mismatch",
    "unsupported_media_type", "payload_too_large", "pdf_resource_limit", "candidate_limit",
    "integrity_failure", "parser_timeout", "parser_failure", "parser_unavailable",
    "storage_unavailable", "processing_failed", "no_candidates", "ocr_unavailable", "unsupported_scan",
]
ERRORS = {
    "research_disabled": 503, "research_unavailable": 503,
    "research_busy": 429, "research_timeout": 504,
    "format_mismatch": 415, "unsupported_dicom_profile": 415,
    "malformed_medical_file": 422, "image_dimensions_exceeded": 413,
    "modality_category_mismatch": 422, "missing_dicom_modality": 422, "unsupported_dicom_modality": 422,
    "patient_metadata_conflict": 409, "study_metadata_conflict": 409,
    "session_required": 401, "forbidden": 403, "not_found": 404, "document_expired": 410,
    "snapshot_limit_exceeded": 413, "cursor_expired": 410, "payload_too_large": 413, "unsupported_media_type": 415,
    "invalid_input": 422, "invalid_correction": 422, "ineligible_finding": 422,
    "version_conflict": 409, "idempotency_conflict": 409, "document_not_ready": 409,
    "review_pending": 409, "review_not_accepted": 409, "unresolved_ambiguity": 409,
    "missing_clinical_date": 422, "incompatible_unit": 422, "missing_source_evidence": 422, "unsupported_publication": 422, "unresolved_publication_conflicts": 409,
    "stale_revision": 409, "stale_document": 409, "temporarily_unavailable": 503,
    "review_unavailable": 503, "integrity_failure": 503,
}
NO_STORE = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}
UPLOAD_REQUEST_LIMIT = MAX_DOCUMENT_BYTES + 65_536
IDEMPOTENCY_PARAMETER = {
    "name": "Idempotency-Key", "in": "header", "required": True,
    "schema": {"type": "string", "format": "uuid"},
}


class FailureOutput(BaseModel):
    code: Failure
    retryable: bool


class DocumentOutput(BaseModel):
    document_id: UUID
    kind: Kind
    status: DocumentState
    received_at: datetime
    expires_at: datetime | None
    supersedes_document_id: UUID | None
    failure: FailureOutput | None


class ClinicalTimeOutput(BaseModel):
    precision: Literal["day", "instant"]
    value: str


class ObservationOutput(BaseModel):
    kind: Literal["observation"]
    code: str | None
    name: str
    value: float | None
    unit: str | None
    effective: ClinicalTimeOutput | None


class MedicationOutput(BaseModel):
    kind: Literal["medication"]
    ingredient_code: str | None
    name: str
    dose: str | None
    route: str | None
    frequency: str | None
    effective: ClinicalTimeOutput | None


class ClinicalTermOutput(BaseModel):
    kind: Literal["clinical_term"]
    code: str | None
    text: str
    effective: ClinicalTimeOutput | None


FindingOutput = Annotated[
    ObservationOutput | MedicationOutput | ClinicalTermOutput, Field(discriminator="kind"),
]


class ReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    candidate_id: UUID
    expected_revision: int = Field(strict=True, ge=1)
    decision: Literal["accept", "reject", "request_clarification", "correct_and_accept"]
    note: str | None = Field(default=None, max_length=2000)
    corrected: dict | None = None


class ReviewOutput(BaseModel):
    review_id: UUID
    candidate_id: UUID
    reviewed_revision: int
    reviewer_id: str
    decision: Decision
    reviewed_at: datetime
    note: str | None
    event_ids: list[UUID] = Field(default_factory=list)
    supersedes_review_id: UUID | None = None
    corrected: FindingOutput | None = None


class AnchorOutput(BaseModel):
    anchor_id: UUID
    page: int
    text: str
    box: tuple[float, float, float, float] | None
    method: Literal["native", "ocr"] | None = None
    start: int | None = None
    end: int | None = None


class CandidateOutput(BaseModel):
    candidate_id: UUID
    revision: int
    run_id: UUID
    parser_version: str
    anchors: list[AnchorOutput]
    extraction_status: Literal["parsed", "needs_clarification"]
    flags: list[str]
    proposed: FindingOutput
    latest_review: ReviewOutput | None
    evidence: dict


class CandidatePage(BaseModel):
    items: list[CandidateOutput]
    next_cursor: str | None


def document_output(record: DocumentRecord, *, current: bool = True) -> DocumentOutput:
    doc = record.document
    status = doc.state
    if current and doc.expires_at is not None and datetime.now(timezone.utc) >= doc.expires_at:
        status = DocumentState.EXPIRED
    return DocumentOutput(
        document_id=doc.document_id, kind=record.kind, status=status,
        received_at=record.received_at, expires_at=doc.expires_at,
        supersedes_document_id=record.supersedes_document_id,
        failure=(FailureOutput(code=record.failure_code, retryable=record.retryable)
                 if record.failure_code else None),
    )


def review_output(review: Review) -> ReviewOutput:
    return ReviewOutput(
        review_id=review.review_id, candidate_id=review.candidate_id,
        reviewed_revision=review.reviewed_revision, reviewer_id=review.reviewer_id,
        decision=review.decision, reviewed_at=review.reviewed_at, note=review.note,
        supersedes_review_id=review.supersedes_review_id,
        corrected=json.loads(review.corrected_json) if review.corrected_json else None,
    )


def candidate_output(row: Candidate, review: Review | None) -> CandidateOutput:
    extraction = json.loads(row.extraction_json)
    finding = extraction["proposed"]
    return CandidateOutput(
        candidate_id=row.candidate_id, run_id=row.run_id, revision=row.revision,
        parser_version=extraction["parser_version"], anchors=extraction["anchors"],
        extraction_status=extraction["extraction_status"], flags=extraction["flags"],
        proposed=finding, evidence=extraction["evidence"],
        latest_review=review_output(review) if review else None,
    )


class DocumentRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def sanitized(request: Request) -> Response:
            request_id = str(uuid4())
            try:
                response = await handler(request)
            except HTTPException as error:
                status = error.status_code
                code = {401: "session_required", 403: "forbidden", 404: "not_found"}.get(status)
                if code is None:
                    status, code = 503, "temporarily_unavailable"
            except DocumentServiceError as error:
                code = str(error)
                status = ERRORS.get(code, 503)
                if status == 503 and code not in {"research_disabled", "research_unavailable"}:
                    code = "temporarily_unavailable"
            except RequestValidationError:
                status, code = 422, "invalid_input"
            except Exception:
                status, code = 503, "temporarily_unavailable"
            else:
                response.headers.update(NO_STORE)
                return response
            return JSONResponse({"error": {"code": code, "request_id": request_id}}, status, headers=NO_STORE)

        return sanitized


def uuid_header(request: Request) -> UUID:
    try:
        return UUID(request.headers.get("Idempotency-Key", ""))
    except ValueError:
        raise DocumentServiceError("invalid_input") from None


def media_type(request: Request) -> str:
    return request.headers.get("content-type", "").split(";", 1)[0].strip().lower()


class UploadTooLarge(MultiPartException):
    pass


class DocumentMultipartParser(MultiPartParser):
    # Starlette 0.38 uses max_file_size as the spool threshold.
    max_file_size = UPLOAD_REQUEST_LIMIT
    spool_max_size = UPLOAD_REQUEST_LIMIT


async def bounded_multipart_stream(request: Request):
    size = 0
    async for chunk in request.stream():
        size += len(chunk)
        if size > UPLOAD_REQUEST_LIMIT:
            raise UploadTooLarge("payload_too_large")
        yield chunk


def build_router(service: DocumentIntegration, *, enable_binary: bool = False) -> APIRouter:
    router = APIRouter(
        prefix=workspace.DOCUMENT_PREFIX, dependencies=[Depends(workspace.authorize)],
        route_class=DocumentRoute, tags=["medical documents"],
    )

    @router.post("", status_code=202, response_model=DocumentOutput,
                 responses={200: {"model": DocumentOutput, "description": "Exact content duplicate"}},
                 openapi_extra={
                     "parameters": [IDEMPOTENCY_PARAMETER],
                     "requestBody": {"required": True, "content": {"multipart/form-data": {"schema": {
                         "type": "object", "required": ["file", "kind"], "additionalProperties": False,
                         "properties": {
                             "file": {"type": "string", "format": "binary"},
                             "kind": {"type": "string", "enum": ["lab_report", "prescription", "discharge_summary", "radiology_report", "clinical_note"]},
                             "supersedes_document_id": {"type": "string", "format": "uuid"},
                         },
                     }}}},
                 })
    async def upload(request: Request, patient_id: str):
        if not enable_binary or service.storage is None or service.retention is None:
            raise DocumentServiceError("temporarily_unavailable")
        if media_type(request) != "multipart/form-data":
            raise DocumentServiceError("unsupported_media_type")
        key = uuid_header(request)
        try:
            parser = DocumentMultipartParser(request.headers, bounded_multipart_stream(request), max_files=1, max_fields=2)
            form = await parser.parse()
            try:
                fields = dict(form)
                file = fields.get("file")
                if (len(form.multi_items()) != len(fields) or not isinstance(file, UploadFile)
                        or not {"kind", "file"} <= fields.keys()
                        or fields.keys() - {"file", "kind", "supersedes_document_id"}):
                    raise DocumentServiceError("invalid_input")
                if (file.content_type or "").strip().lower() != PDF_MEDIA_TYPE:
                    raise DocumentServiceError("unsupported_media_type")
                content = await file.read(MAX_DOCUMENT_BYTES + 1)
                if len(content) > MAX_DOCUMENT_BYTES:
                    raise DocumentServiceError("payload_too_large")
                if not content.startswith(b"%PDF-"):
                    raise DocumentServiceError("format_mismatch")
                predecessor = UUID(fields["supersedes_document_id"]) if "supersedes_document_id" in fields else None
            finally:
                await form.close()
        except UploadTooLarge:
            raise DocumentServiceError("payload_too_large") from None
        except DocumentServiceError:
            raise
        except (HTTPException, MultiPartException, TypeError, ValueError, AttributeError):
            raise DocumentServiceError("invalid_input") from None
        receipt = await run_in_threadpool(
            service.upload, request.cookies.get(workspace.COOKIE), patient_id, key, content,
            fields["kind"], file.content_type, predecessor,
        )
        request.state.audit_in_mutation = True
        return JSONResponse(jsonable_encoder(document_output(receipt.record, current=False)),
                            status_code=receipt.status_code)

    @router.get("/{document_id}", response_model=DocumentOutput)
    def status(request: Request, patient_id: str, document_id: UUID):
        return document_output(service.status(request.cookies.get(workspace.COOKIE), patient_id, document_id))

    @router.get("/{document_id}/original", response_class=Response, responses={
        200: {"content": {PDF_MEDIA_TYPE: {"schema": {"type": "string", "format": "binary"}}}},
    })
    def original(request: Request, patient_id: str, document_id: UUID):
        if not enable_binary or service.storage is None:
            raise DocumentServiceError("temporarily_unavailable")
        mime, content = service.original_with_type(request.cookies.get(workspace.COOKIE), patient_id, document_id)
        extension = {"application/pdf": "pdf", "image/jpeg": "jpg", "image/png": "png"}[mime]
        return Response(content, media_type=mime, headers={
            "Content-Disposition": f'attachment; filename="document.{extension}"',
            "Content-Security-Policy": "sandbox",
        })

    @router.get("/{document_id}/candidates", response_model=CandidatePage)
    def candidates(request: Request, patient_id: str, document_id: UUID,
                   limit: Annotated[int, Query(ge=1, le=100)] = 50,
                   cursor: Annotated[str | None, Query(max_length=2048)] = None):
        rows, next_cursor = service.candidates(request.cookies.get(workspace.COOKIE), patient_id,
                                               document_id, limit, cursor)
        return CandidatePage(items=[candidate_output(row, review) for row, review in rows], next_cursor=next_cursor)

    @router.post("/{document_id}/reviews", status_code=201, response_model=ReviewOutput,
                 openapi_extra={
                     "parameters": [IDEMPOTENCY_PARAMETER],
                     "requestBody": {"required": True,
                                     "content": {"application/json": {"schema": ReviewInput.model_json_schema(
                                         mode="validation",
                                     )}}},
                 })
    async def review(request: Request, patient_id: str, document_id: UUID):
        if media_type(request) != "application/json":
            raise DocumentServiceError("unsupported_media_type")
        key = uuid_header(request)
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > 32_768:
                raise DocumentServiceError("payload_too_large")
            body.extend(chunk)
        try:
            payload = ReviewInput.model_validate_json(body)
        except ValidationError:
            raise DocumentServiceError("invalid_input") from None
        result = await run_in_threadpool(
            service.review, request.cookies.get(workspace.COOKIE), patient_id, document_id, key,
            ReviewRequest(payload.candidate_id, payload.expected_revision, Decision(payload.decision),
                          payload.note, payload.corrected),
        )
        request.state.audit_in_mutation = True
        return review_output(result)

    return router


def mount_document_api(app: FastAPI, *, service: DocumentIntegration | None = None,
                       enable_binary: bool = False) -> None:
    if os.getenv(FEATURE_FLAG) != "1":
        return
    if not workspace.AUTH_ENABLED or service is None:
        raise RuntimeError("The document API requires authenticated workspace persistence.")
    if enable_binary and (service.storage is None or service.retention is None):
        raise RuntimeError("Document binary operations require private storage and retention.")
    app.include_router(build_router(service, enable_binary=enable_binary))
