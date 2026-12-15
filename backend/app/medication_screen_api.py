"""Clinician-only hypothetical screening against dated synthetic safety charts."""
from typing import Callable
from uuid import UUID, uuid4
import json

from fastapi import APIRouter, FastAPI, HTTPException, Query, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text

from . import patient_access, postgres_store, workspace
from .medication_screen import Candidate, EvidenceUnavailable, LIMIT, digest, screen
from .safety_store import read_chart

BASE = "/digital-twin/{patient_id}/experimental-medication-screen"


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    additions: list[Candidate] = Field(max_length=LIMIT)
    expected: str | None = Field(None, pattern="^[0-9a-f]{64}$")


def mount_medication_screen(app: FastAPI, actor: Callable):
    router = APIRouter(tags=["medication research"])

    def authorize(request, patient_id):
        user = actor(request, patient_id, ("doctor","clinician_reviewer"))
        if request.state.user["role"] == "doctor":
            for scope in ("records:read", "medications:manage"):
                allowed, grant = patient_access.access_allowed(user, "doctor", patient_id, scope)
                if not allowed or str(grant) != request.state.patient_access_event.get("grant_id"):
                    raise HTTPException(403, "Medication access unavailable.")
        return user

    def analyze(conn, patient_id, additions):
        chart = read_chart(conn, patient_id)
        try:
            return screen(chart, additions)
        except EvidenceUnavailable:
            raise HTTPException(503, "Reference unavailable. Screening withheld.") from None
        except ValueError:
            raise HTTPException(422, "Check chart and scenario size. Maximum 12 entries.") from None

    @router.get(BASE)
    def current(patient_id: str, request: Request, offset: int = Query(0,ge=0,le=100000)):
        with postgres_store.workspace_transaction(False,patient_id) as conn:
            authorize(request,patient_id)
            rows = conn.execute(text("""SELECT analysis_id, created_at, result->>'version' AS version
                FROM medtwin_medication_screens WHERE patient_id=:p
                ORDER BY created_at DESC, analysis_id DESC LIMIT 11 OFFSET :skip"""),
                dict(p=patient_id, skip=offset)).mappings().all()
            try:
                active = analyze(conn, patient_id, [])
            except HTTPException as exc:
                if exc.status_code not in (422,503):
                    raise
                return dict(chart=None, unavailable=exc.detail, history=rows[:10], more=len(rows)>10)
            return dict(chart=active, history=rows[:10], more=len(rows)>10)

    @router.post(BASE)
    def run(patient_id: str, request: Request, scenario: Scenario):
        # An expected digest requests saving a previously reviewed preview.
        with postgres_store.workspace_transaction(True,patient_id) as conn:
            user = authorize(request,patient_id)
            result = analyze(conn,patient_id,scenario.additions)
            if not result["medications"]:
                raise HTTPException(422,"Add a medication to this scenario.")
            token = digest(result)
            saved = None
            if scenario.expected:
                if token != scenario.expected:
                    raise HTTPException(409,"Chart or scenario changed. Run again.")
                saved = uuid4()
                conn.execute(text("""INSERT INTO medtwin_medication_screens
                    (analysis_id,patient_id,requested_by,result)
                    VALUES (:id,:p,:u,CAST(:result AS jsonb))"""),
                    dict(id=saved,p=patient_id,u=user,result=json.dumps(result)))
            workspace.audit_mutation(request, conn)
            return dict(analysis_id=saved, result=result, digest=token)

    @router.get(BASE+"/{analysis_id}")
    def retrieve(patient_id: str, analysis_id: UUID, request: Request):
        with postgres_store.workspace_transaction(False,patient_id) as conn:
            authorize(request,patient_id)
            row = conn.execute(text("""SELECT analysis_id,created_at,result
                FROM medtwin_medication_screens WHERE patient_id=:p AND analysis_id=:id"""),
                dict(p=patient_id,id=analysis_id)).mappings().first()
            if not row:
                raise HTTPException(404,"Analysis unavailable.")
            return dict(row)

    app.include_router(router)
