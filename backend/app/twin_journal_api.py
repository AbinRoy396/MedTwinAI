"""Authenticated research measurements in patient-owned research streams."""
from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Query, Request, Response
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictFloat, StrictInt
from sqlalchemy import text

from ai.digital_twin.models import VitalSign, VitalType
from . import postgres_store, workspace
from .twin_forecast import egfr_series
from .twin_multidisease import indicator_series
from .twin_replay import Revision, RevisionJournal
from .twin_simulation import Indicator, Projection, Result, Settings, VERSION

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
    through_revision: StrictInt | None = Field(default=None, ge=1, le=2147483647)
    multipliers: list[Annotated[StrictFloat, Field(ge=.5, le=1.5)]] = Field(default_factory=list, max_length=5)


class ScenarioComparison(BaseModel):
    multiplier: float
    projection: Projection
    difference: float | None
    reason: str | None


class SnapshotProvenance(BaseModel):
    schema_version: str
    journal_sha256: str
    configuration_sha256: str
    revision_count: int
    scope: str


class Snapshot(BaseModel):
    revision: int
    method_version: str
    output: Result
    provenance: SnapshotProvenance
    comparisons: list[ScenarioComparison] = Field(default_factory=list)


class EncounterSummary(BaseModel):
    encounter_id: UUID
    created_at: AwareDatetime
    revision: int


class ModalitySummary(BaseModel):
    count: int
    withheld: int
    latest: AwareDatetime | None


class EncounterEvidence(BaseModel):
    revision: int
    as_of: AwareDatetime
    modalities: dict[str, ModalitySummary]
    present: dict[str, bool]
    age_seconds: dict[str, float | None]
    fusion_available: Literal[False]
    diagnostic_approval: Literal[False]
    withdrawn: int
    superseded: int
    scope: str


class EncounterRepresentation(BaseModel):
    revision: int
    scope: str
    encoder_version: str
    features: dict[str, list[float]]
    present: dict[str, bool]
    feature_present: dict[str, list[bool]]
    age_seconds: dict[str, float | None]
    quality: dict[str, float | None]
    provenance: dict[str, dict[str, str] | None]
    fusion_available: Literal[False]
    diagnostic_approval: Literal[False]


class HistoricalReading(BaseModel):
    revision: int
    accepted_at: AwareDatetime
    source: str
    reference: str
    indicator: Indicator
    measured: AwareDatetime
    recorded: AwareDatetime
    value: float | None
    unit: str


def _cutoff(value):
    now = datetime.now(timezone.utc)
    if value is None:
        return now
    try:
        at = value.astimezone(timezone.utc)
    except (OverflowError, ValueError):
        raise HTTPException(422, "Invalid cutoff.") from None
    if at > now:
        raise HTTPException(422, "Future cutoff.")
    return at


def _stored_time(value):
    # SQLite test fixtures use UTC CURRENT_TIMESTAMP. PostgreSQL returns aware datetimes.
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def mount_journal(app, actor):
    router = APIRouter(tags=["digital twin"])

    def check(conn, request, patient, encounter, at=None):
        username = actor(request, patient, ROLES)
        created = conn.execute(text("""
            SELECT created_at FROM medtwin_twin_encounters
            WHERE patient_id=:p AND encounter_id=:e"""),
            dict(p=patient, e=encounter)).scalar_one_or_none()
        if created is None or (at is not None and _stored_time(created) > at):
            raise HTTPException(404, "Research encounter unavailable.")
        return username

    def scoped(request, patient_id, encounter_id, at=None):
        def authorize(conn, patient, encounter, write):
            return check(conn, request, patient, encounter_id, at)
        return RevisionJournal(patient_id, str(encounter_id), authorize=authorize)

    @router.get(BASE)
    def encounters(patient_id: str, request: Request, response: Response,
                   cutoff: AwareDatetime | None = None, limit: int = Query(10, ge=1, le=50),
                   offset: int = Query(0, ge=0, le=100000)) -> list[EncounterSummary]:
        """Discover this patient's research streams and their last visible revisions."""
        response.headers["Cache-Control"] = "private, no-store"
        at = _cutoff(cutoff)
        with postgres_store.workspace_transaction(False, patient_id) as conn:
            actor(request, patient_id, ROLES)
            rows = conn.execute(text("""
                SELECT e.encounter_id, e.created_at, COALESCE((
                    SELECT max(r.revision) FROM medtwin_twin_revisions r
                    WHERE r.patient_id=e.patient_id AND r.encounter=CAST(e.encounter_id AS text)
                    AND r.accepted_at<=:at), 0) AS revision
                FROM medtwin_twin_encounters e WHERE e.patient_id=:p AND e.created_at<=:at
                ORDER BY e.created_at DESC, e.encounter_id DESC LIMIT :n OFFSET :skip"""),
                dict(p=patient_id, at=at, n=limit, skip=offset))
            return [EncounterSummary(encounter_id=r.encounter_id, created_at=_stored_time(r.created_at),
                                     revision=r.revision) for r in rows]

    @router.get(BASE + "/{encounter_id}/revisions")
    def revisions(patient_id: str, encounter_id: UUID, request: Request, response: Response,
                  cutoff: AwareDatetime | None = None, limit: int = Query(10, ge=1, le=50),
                  before: int = Query(2_147_483_648, ge=1, le=2_147_483_648)) -> list[HistoricalReading]:
        """Read changes in descending revision order. A null value means withdrawal."""
        response.headers["Cache-Control"] = "private, no-store"
        at = _cutoff(cutoff)
        with postgres_store.workspace_transaction(False, patient_id) as conn:
            check(conn, request, patient_id, encounter_id, at)
            rows = conn.execute(text("""
                SELECT revision, accepted_at, payload FROM medtwin_twin_revisions
                WHERE patient_id=:p AND encounter=:e AND accepted_at<=:at AND revision<:before
                ORDER BY revision DESC LIMIT :n"""),
                dict(p=patient_id, e=str(encounter_id), at=at, n=limit, before=before))
            items = []
            for r in rows:
                try:
                    row = Revision.model_validate_json(r.payload)
                    accepted = _stored_time(r.accepted_at)
                    if ((row.patient, row.encounter) != (patient_id, str(encounter_id))
                            or row.recorded > accepted or accepted > at):
                        raise ValueError("invalid revision")
                    items.append(HistoricalReading(revision=r.revision, accepted_at=accepted,
                        **row.model_dump(mode="json", exclude={"patient", "encounter"})))
                except (ValueError, OverflowError):
                    raise HTTPException(409, "Journal history is inconsistent.") from None
            return items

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

    @router.get(BASE + "/{encounter_id}/evidence", response_model=EncounterEvidence)
    def evidence_inventory(patient_id: str, encounter_id: UUID, request: Request, response: Response,
                           cutoff: AwareDatetime | None = None,
                           through_revision: int | None = Query(None, ge=1, le=2147483647)):
        response.headers["Cache-Control"] = "private, no-store"
        at = _cutoff(cutoff)
        try:
            return scoped(request, patient_id, encounter_id, at).evidence_snapshot(
                at, through_revision=through_revision)
        except (ValueError, OverflowError):
            raise HTTPException(409, "Journal evidence unavailable.") from None

    @router.get(BASE + "/{encounter_id}/representation", response_model=EncounterRepresentation)
    def research_representation(patient_id: str, encounter_id: UUID, request: Request, response: Response,
                                cutoff: AwareDatetime | None = None,
                                through_revision: int | None = Query(None, ge=1, le=2147483647)):
        response.headers["Cache-Control"] = "private, no-store"
        at = _cutoff(cutoff)
        try:
            return scoped(request, patient_id, encounter_id, at).representation_snapshot(
                at, through_revision=through_revision)
        except (ValueError, OverflowError):
            raise HTTPException(409, "Research representation unavailable.") from None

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
    def research_snapshot(patient_id: str, encounter_id: UUID, request: Request, response: Response,
                          payload: ReplayRequest) -> Snapshot:
        """Reconstruct observations accepted by the cutoff. The live chart is excluded."""
        response.headers["Cache-Control"] = "private, no-store"
        try:
            at = _cutoff(payload.cutoff)
            if len(set(payload.multipliers)) != len(payload.multipliers):
                raise ValueError("duplicate scenarios")
            settings = [payload.settings] + [payload.settings.model_copy(update={"slope_multiplier": m})
                                             for m in payload.multipliers]
            revision, results, provenance = scoped(request, patient_id, encounter_id, at).snapshot_many(
                at, settings, through_revision=payload.through_revision, include_provenance=True)
        except (ValueError, OverflowError):
            raise HTTPException(422, "Cannot reconstruct this snapshot.") from None
        return Snapshot(revision=revision, output=results[0], method_version=VERSION, provenance=provenance,
                        comparisons=[ScenarioComparison(multiplier=m, projection=result.alternative,
                                                        difference=result.difference, reason=result.reason)
                                     for m, result in zip(payload.multipliers, results[1:], strict=True)])

    app.include_router(router)
