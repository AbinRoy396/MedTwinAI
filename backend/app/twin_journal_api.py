"""Authenticated research measurements in patient-owned research streams."""
from datetime import datetime, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictFloat, StrictInt
from sqlalchemy import text

from ai.digital_twin.models import VitalSign, VitalType
from . import postgres_store, workspace
from .twin_forecast import egfr_series
from .twin_multidisease import indicator_series
from .twin_replay import Revision, RevisionJournal
from .twin_simulation import Indicator, Result, Settings, VERSION

BASE = "/digital-twin/{patient_id}/experimental-encounters"
ROLES = ("clinician_reviewer", "doctor")


class NewResearchEncounter(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    request_id: UUID


class Observation(NewResearchEncounter):
    expected: StrictInt = Field(ge=0, le=2_147_483_646)
    source: str = Field(min_length=1, max_length=100)
    reference: str = Field(min_length=1, max_length=100)
    measured: AwareDatetime
    recorded: AwareDatetime
    indicator: Indicator
    unit: str = Field(min_length=1, max_length=40)
    value: StrictFloat | None

    def revision(self, patient_id, encounter_id):
        row = Revision(patient=patient_id, encounter=str(encounter_id),
                       indicator=VitalType(self.indicator),
                       **self.model_dump(exclude={"expected", "request_id", "indicator"}))
        if row.recorded.astimezone(timezone.utc) > datetime.now(timezone.utc):
            raise ValueError("future recording")
        point = VitalSign(row.indicator, row.value if row.value is not None else 0.,
                          row.unit, row.measured, source=row.source, recorded_at=row.recorded)
        if not (egfr_series([point]) if self.indicator == "egfr"
                else indicator_series([point], self.indicator)):
            raise ValueError("unsupported unit or value")
        return row


class ReplayRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cutoff: AwareDatetime
    settings: Settings


class Snapshot(BaseModel):
    revision: int
    method_version: str
    output: Result


def mount_journal(app, actor):
    router = APIRouter(tags=["digital twin"])

    def scoped(request, patient_id, encounter_id):
        def authorize(conn, patient, encounter, write):
            username = actor(request, patient, ROLES)
            if not conn.execute(text("""
                SELECT 1 FROM medtwin_twin_encounters
                WHERE patient_id=:p AND encounter_id=:e"""),
                dict(p=patient, e=encounter_id)).scalar_one_or_none():
                raise HTTPException(404, "Research encounter unavailable.")
            return username
        return RevisionJournal(patient_id, str(encounter_id), authorize=authorize)

    @router.post(BASE)
    def create_encounter(patient_id: str, request: Request, payload: NewResearchEncounter):
        """Create a research stream. This does not establish a clinical visit."""
        with postgres_store.workspace_transaction(True, patient_id) as conn:
            username = actor(request, patient_id, ROLES)
            args = dict(p=patient_id, u=username, k=payload.request_id)
            encounter = conn.execute(text("""
                SELECT encounter_id FROM medtwin_twin_encounters
                WHERE patient_id=:p AND created_by=:u AND request_id=:k"""), args).scalar_one_or_none()
            if encounter is None:
                encounter = uuid4()
                conn.execute(text("""
                    INSERT INTO medtwin_twin_encounters (encounter_id,patient_id,created_by,request_id)
                    VALUES (:e,:p,:u,:k)"""), dict(**args, e=encounter))
            workspace.audit_mutation(request, conn)
            return {"encounter_id": encounter, "research_only": True}

    @router.post(BASE + "/{encounter_id}/revisions")
    def record_observation(patient_id: str, encounter_id: UUID, request: Request, payload: Observation):
        """Append a reading, correct its source/reference pair or withdraw it with null."""
        try:
            row = payload.revision(patient_id, encounter_id)
        except (ValueError, OverflowError):
            raise HTTPException(422, "Invalid observation, timestamps or units.") from None
        try:
            revision = scoped(request, patient_id, encounter_id).append(
                row, expected=payload.expected, request_id=payload.request_id,
                audit=lambda conn: workspace.audit_mutation(request, conn))
        except ValueError:
            raise HTTPException(409, "Conflicting observation or stale revision.") from None
        return {"revision": revision, "research_only": True}

    @router.post(BASE + "/{encounter_id}/snapshot")
    def research_snapshot(patient_id: str, encounter_id: UUID, request: Request, payload: ReplayRequest) -> Snapshot:
        """Reconstruct observations accepted by the cutoff. The live chart is excluded."""
        try:
            if payload.cutoff.astimezone(timezone.utc) > datetime.now(timezone.utc):
                raise ValueError("future cutoff")
            revision, result = scoped(request, patient_id, encounter_id).snapshot(
                payload.cutoff, payload.settings)
        except (ValueError, OverflowError):
            raise HTTPException(422, "Cannot reconstruct this snapshot.") from None
        return Snapshot(revision=revision, output=result, method_version=VERSION)

    app.include_router(router)
