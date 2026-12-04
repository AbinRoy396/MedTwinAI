"""Unmounted clinical transport adapters. No router or production activation switch."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .clinical_api_contracts import (
    ComparisonBody, ComparisonContract, EvidenceRequest, EvidenceSummaryContract,
    ObservationPage, PageQuery, project_comparison, project_evidence_summary, project_observation_page,
)
from .clinical_evidence import PostgresClinicalEvidenceReader
from .document_lifecycle import DocumentServiceError
from .document_postgres import PostgresDocumentRepository
from .treatment_option_comparison import ComparisonRequest, PostgresTreatmentOptionComparer


CLINICAL_REQUEST_BYTES = 32_768
ERROR_STATUS = {
    "session_required": 401, "forbidden": 403, "not_found": 404,
    "cursor_expired": 410, "payload_too_large": 413, "invalid_input": 422,
    "invalid_cursor": 422, "invalid_comparison_options": 422,
}


class ClinicalPath(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    patient_id: Annotated[str, Field(min_length=1, max_length=128)]


def error_status(error: DocumentServiceError) -> tuple[int, str]:
    """Use stable, safe codes without echoing internal error text."""
    code = str(error)
    return (ERROR_STATUS[code], code) if code in ERROR_STATUS else (503, "temporarily_unavailable")


def _path(patient_id: str) -> str:
    try:
        validated = ClinicalPath(patient_id=patient_id)
    except ValidationError:
        raise DocumentServiceError("invalid_input") from None
    if not validated.patient_id.isprintable() or validated.patient_id != validated.patient_id.strip():
        raise DocumentServiceError("invalid_input")
    return validated.patient_id


def _decode(body: bytes, schema):
    # An eventual HTTP boundary must enforce this cap during streaming too.
    if not isinstance(body, bytes):
        raise DocumentServiceError("invalid_input")
    if len(body) > CLINICAL_REQUEST_BYTES:
        raise DocumentServiceError("payload_too_large")
    try:
        return schema.model_validate_json(body)
    except ValidationError:
        raise DocumentServiceError("invalid_input") from None


class ClinicalApiAdapter:
    """Bind existing clinician-authorized services to explicit transport DTOs."""

    def __init__(self, documents: PostgresDocumentRepository):
        self.reader = PostgresClinicalEvidenceReader(documents)
        self.comparer = PostgresTreatmentOptionComparer(self.reader)

    def observations(self, token: str, patient_id: str, *, limit: int = 50,
                     cursor: str | None = None) -> ObservationPage:
        try:
            page = PageQuery(limit=limit, cursor=cursor)
        except ValidationError:
            raise DocumentServiceError("invalid_input") from None
        return project_observation_page(self.reader.history.page(token, _path(patient_id), page.limit, page.cursor))

    def evidence(self, token: str, patient_id: str, body: bytes = b"{}") -> EvidenceSummaryContract:
        request = _decode(body, EvidenceRequest)
        refs = tuple((item.document_id, item.candidate_id) for item in request.candidate_refs)
        return project_evidence_summary(self.reader.load(token, _path(patient_id), candidate_refs=refs))

    def compare(self, token: str, patient_id: str, body: bytes) -> ComparisonContract:
        request = _decode(body, ComparisonBody)
        refs = tuple((item.document_id, item.candidate_id) for item in request.candidate_refs)
        result = self.comparer.compare(token, _path(patient_id), ComparisonRequest(options=request.options),
                                       candidate_refs=refs)
        return project_comparison(result)
