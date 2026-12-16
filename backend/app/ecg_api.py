"""Authenticated analysis. No original files, paths or patient identifiers in responses."""
from datetime import datetime
from typing import Callable, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, FastAPI, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text

from . import patient_access, postgres_store, workspace
from .ecg_signal import LIMITS, METHOD, VERSION, Upload, analyze, decode, preview

BASE = "/digital-twin/{patient_id}/experimental-ecg"
ROLES = ("clinician_reviewer", "doctor")


class Classification(BaseModel):
    status: Literal["withheld"] = "withheld"
    model_version: None = None
    reason: str = "MIT-BIH research benchmark only. Generalization to uploaded recordings is unverified."


class Measurements(BaseModel):
    rate_bpm: float
    rr_ms: list[float]
    mean_rr_ms: float
    median_rr_ms: float
    sd_rr_ms: float | None
    rmssd_ms: float | None


class Result(BaseModel):
    quality: Literal["usable", "insufficient"]
    reason: str | None
    measurements: Measurements | None
    peaks: list[int]
    preview: list[tuple[int, float]]
    method: str = METHOD
    limitations: str = LIMITS
    classification: Classification


class Record(BaseModel):
    analysis_id: UUID
    recorded_at: datetime
    analyzed_at: datetime
    source_format: str
    sampling_hz: int
    sample_count: int
    lead: str
    input_unit: str
    version: str


class Detail(Record):
    result: Result


class Summary(Record):
    quality: str
    rate_bpm: float | None
    classification_status: str



class ReviewInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    disposition: Literal["reviewed", "needs_follow_up", "uninterpretable"]
    notes: str = Field(min_length=1, max_length=2000)


class ReviewRecord(ReviewInput):
    purpose: Literal["research_annotation"] = "research_annotation"
    diagnostic_approval: Literal[False] = False
    review_id: UUID
    analysis_id: UUID
    reviewed_by: str
    created_at: datetime


FIELDS = "analysis_id, recorded_at, analyzed_at, source_format, sampling_hz, sample_count, lead, input_unit, version"


def mount_ecg(app: FastAPI, actor: Callable) -> None:
    router = APIRouter(tags=["experimental ECG"])

    def authorize(request: Request, patient_id: str) -> str:
        user = actor(request, patient_id, ROLES)
        if request.state.user["role"] == "doctor":
            allowed, grant = patient_access.access_allowed(user, "doctor", patient_id, "records:read")
            if not allowed or str(grant) != request.state.patient_access_event.get("grant_id"):
                raise HTTPException(403, "Active read grant required.")
        return user

    @router.post(BASE, status_code=201)
    def upload(patient_id: str, request: Request, payload: Upload) -> Detail:
        # Avoid holding the patient write lock during parsing and filtering.
        with postgres_store.workspace_transaction(False, patient_id):
            authorize(request, patient_id)
        try:
            x = decode(payload)
        except (ValueError, OverflowError):
            raise HTTPException(422, "Invalid waveform. Check format, contiguous samples, duration, gain and units.") from None
        signal = analyze(x, payload.sampling_hz)
        classification = (Classification() if signal["measurements"] else
                          Classification(reason="Insufficient signal quality. No rhythm inference."))
        result = Result(**signal, preview=preview(x, signal["peaks"]), classification=classification)
        with postgres_store.workspace_transaction(True, patient_id) as conn:
            user = authorize(request, patient_id)
            row = conn.execute(text(f"""INSERT INTO medtwin_ecg_analyses
                (analysis_id, patient_id, requested_by, recorded_at, source_format, sampling_hz,
                 sample_count, lead, input_unit, version, result)
                VALUES (:id,:patient,:actor,:recorded,:fmt,:hz,:n,:lead,:unit,:version,CAST(:result AS jsonb))
                RETURNING {FIELDS}, result"""),
                dict(id=uuid4(), patient=patient_id, actor=user, recorded=datetime.fromisoformat(
                    payload.recorded_at.replace("Z", "+00:00")), fmt=payload.format, hz=payload.sampling_hz,
                    n=len(x), lead=payload.lead, unit=payload.unit, version=VERSION,
                    result=result.model_dump_json())).mappings().one()
            workspace.audit_mutation(request, conn)
            return Detail.model_validate(row)

    @router.get(BASE)
    def history(patient_id: str, request: Request, limit: int = Query(10, ge=1, le=50),
                offset: int = Query(0, ge=0, le=100000)) -> list[Summary]:
        with postgres_store.workspace_transaction(False, patient_id) as conn:
            authorize(request, patient_id)
            rows = conn.execute(text(f"""SELECT {FIELDS},result->>'quality' AS quality,
                result->'measurements'->>'rate_bpm' AS rate_bpm,
                result->'classification'->>'status' AS classification_status
                FROM medtwin_ecg_analyses WHERE patient_id=:p
                ORDER BY recorded_at DESC,analysis_id DESC LIMIT :n OFFSET :skip"""),
                dict(p=patient_id, n=limit, skip=offset)).mappings()
            return [Summary.model_validate(row) for row in rows]

    @router.get(BASE + "/{analysis_id}")
    def detail(patient_id: str, analysis_id: UUID, request: Request) -> Detail:
        with postgres_store.workspace_transaction(False, patient_id) as conn:
            authorize(request, patient_id)
            row = conn.execute(text(f"""SELECT {FIELDS},result FROM medtwin_ecg_analyses
                WHERE patient_id=:p AND analysis_id=:id"""), dict(p=patient_id, id=analysis_id)).mappings().first()
            if not row:
                raise HTTPException(404, "Analysis unavailable.")
            return Detail.model_validate(row)

    @router.get(BASE + "/{analysis_id}/classification")
    def classification_result(patient_id: str, analysis_id: UUID, request: Request) -> Classification:
        return detail(patient_id, analysis_id, request).result.classification


    @router.get(BASE + "/{analysis_id}/reviews")
    def list_reviews(patient_id: str, analysis_id: UUID, request: Request,
                     offset: int = Query(0, ge=0)) -> list[ReviewRecord]:
        with postgres_store.workspace_transaction(False, patient_id) as conn:
            authorize(request, patient_id)
            exists = conn.execute(text("""SELECT 1 FROM medtwin_ecg_analyses
                WHERE patient_id=:p AND analysis_id=:id"""),
                dict(p=patient_id, id=analysis_id)).first()
            if not exists:
                raise HTTPException(404, "Analysis unavailable.")
            rows = conn.execute(text("""SELECT review_id,analysis_id,reviewed_by,disposition,notes,created_at
                FROM medtwin_ecg_reviews WHERE patient_id=:p AND analysis_id=:id
                ORDER BY created_at DESC,review_id DESC LIMIT 50 OFFSET :offset"""),
                dict(p=patient_id, id=analysis_id, offset=offset)).mappings()
            return [ReviewRecord.model_validate(row) for row in rows]

    @router.post(BASE + "/{analysis_id}/reviews", status_code=201)
    def add_review(patient_id: str, analysis_id: UUID, request: Request, payload: ReviewInput) -> ReviewRecord:
        with postgres_store.workspace_transaction(True, patient_id) as conn:
            user = authorize(request, patient_id)
            # Do not allow a review to be attached to another patient's recording.
            analysis = conn.execute(text("""SELECT result FROM medtwin_ecg_analyses
                WHERE patient_id=:p AND analysis_id=:id"""),
                dict(p=patient_id, id=analysis_id)).first()
            if not analysis:
                raise HTTPException(404, "Analysis unavailable.")
            evidence = analysis.result
            if payload.disposition == "reviewed" and (
                evidence.get("quality") != "usable" or not evidence.get("measurements")
            ):
                raise HTTPException(422, "Measurements unavailable. Record follow-up or uninterpretable.")
            row = conn.execute(text("""INSERT INTO medtwin_ecg_reviews
                (review_id,patient_id,analysis_id,reviewed_by,disposition,notes)
                VALUES (:review,:p,:id,:actor,:disposition,:notes)
                RETURNING review_id,analysis_id,reviewed_by,disposition,notes,created_at"""),
                dict(review=uuid4(),p=patient_id,id=analysis_id,actor=user,
                     disposition=payload.disposition,notes=payload.notes)).mappings().one()
            workspace.audit_mutation(request, conn)
            return ReviewRecord.model_validate(row)

    app.include_router(router)
