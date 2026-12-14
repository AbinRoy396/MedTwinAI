"""Synthetic chart review, versioned findings and patient-visible disposition."""
from hashlib import sha256
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from pydantic import ValidationError

from . import postgres_store as store, workspace
from .medication_reference import UNAVAILABLE
from .safety_chart import Course, Symptom, Chart, Observation, UNITS
from .safety_rules import evaluate, Finding, quality
from .safety_store import RULE, EvidenceUnavailable, insert_row, read_chart, require_reference

BASE = "/patients/{patient_id}/safety"
GUIDE = "https://kdigo.org/wp-content/uploads/2024/03/KDIGO-2024-CKD-Guideline.pdf#page=44"


class Review(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    alert_id: UUID
    revision: int = Field(strict=True, ge=0)
    decision: Literal["reviewed", "acknowledged", "further_assessment", "dismissed"]
    reason: str = Field(min_length=1, max_length=500)


class Alert(BaseModel):
    alert_id: UUID
    finding: Finding
    revision: int
    decision: str
    history: list[dict]


class Report(BaseModel):
    display_name: str
    age: int | None
    chart: Chart
    trend_quality: dict[str, str]
    alerts: list[Alert]
    review_log: list[dict]
    predictions: list[dict]
    guidance: list[str]
    guideline_url: str | None
    rule_version: str = RULE
    limitations: str = ("Synthetic snapshot only. Partial US evidence pending independent review. "
                        "No safety clearance or prescription. Verify other records separately.")


def fingerprint(chart):
    return sha256(chart.model_dump_json().encode()).hexdigest()


def capture(conn, patient, chart):
    require_reference(conn)
    for index, item in enumerate(evaluate(chart)):
        conn.execute(text("""INSERT INTO medtwin_medication_safety_alerts
            (patient_id,rule_version,snapshot,finding_key,finding)
            VALUES (:p,:rule,:snap,:key,CAST(:finding AS jsonb)) ON CONFLICT DO NOTHING"""),
            dict(p=patient, rule=RULE, snap=fingerprint(chart), key=str(index), finding=item.model_dump_json()))


def report(conn, patient, chart, clinician):
    require_reference(conn)
    rows = conn.execute(text("""SELECT a.alert_id,a.finding,
          coalesce(jsonb_agg(jsonb_build_object('decision',r.decision,'reason',r.reason,
             'actor',r.actor,'at',r.created_at) ORDER BY r.revision)
             FILTER (WHERE r.revision IS NOT NULL),'[]') AS history
        FROM medtwin_medication_safety_alerts a LEFT JOIN medtwin_clinician_reviews r
          USING(patient_id,alert_id)
        WHERE a.patient_id=:p AND a.rule_version=:rule AND a.snapshot=:snap
        GROUP BY a.patient_id,a.alert_id ORDER BY a.finding_key::int"""),
        dict(p=patient, rule=RULE, snap=fingerprint(chart))).all()
    if [r.finding for r in rows] != [f.model_dump(mode="json") for f in evaluate(chart)]:
        raise HTTPException(409, "Safety evidence changed. Reassess the snapshot.")
    alerts = []
    for row in rows:
        decision = row.history[-1]["decision"] if row.history else "pending"
        if not clinician and decision != "reviewed":
            continue
        alerts.append(Alert(alert_id=row.alert_id, finding=row.finding, decision=decision,
                            revision=len(row.history), history=row.history if clinician else []))
    guidance = []
    if clinician and "type 2 diabetes" in chart.conditions:
        guidance = [
            "KDIGO 2024 §3.6.3 covers ACE inhibitors or ARBs for diabetes with CKD G1–G4 and "
            "albuminuria A2–A3. Establish CKD stage and UACR first. Review blood pressure, "
            "creatinine and potassium monitoring (§3.6.2 practice point).",
            "KDIGO 2024 §3.7.1 discusses SGLT2 inhibitors in type 2 diabetes with confirmed CKD "
            "and eGFR ≥20 mL/min/1.73 m². This chart does not establish eligibility.",
            "Confirm chronicity, indication, albuminuria, current therapies, contraindications, "
            "renal monitoring and acute illness or surgery context. Check local product labeling.",
        ]
    predictions = [{k: row.get(k) for k in ("condition", "prediction", "generated_at", "model_version",
                    "model_status", "warning", "top_contributors")} for row in store.read_patient_predictions(patient)]
    profile = store.read_patient(patient)
    log = []
    if clinician:
        log = [dict(row) for row in conn.execute(text("""
            SELECT r.created_at, r.actor, r.decision, r.revision, a.rule_version,
                   a.finding->>'alert_type' AS finding_type, a.snapshot=:snapshot AND
                   a.rule_version=:rule AS current_snapshot
              FROM medtwin_clinician_reviews r JOIN medtwin_medication_safety_alerts a
              USING(patient_id,alert_id) WHERE r.patient_id=:p
              ORDER BY r.created_at DESC, r.revision DESC LIMIT 50
        """), dict(p=patient, snapshot=fingerprint(chart), rule=RULE)).mappings()]
    trend_quality = {code: quality([p for p in chart.observations if p.code == code], chart.as_of)
                     for code in UNITS}
    return Report(display_name=profile["display_name"], age=profile.get("age"), trend_quality=trend_quality,
                  chart=chart, alerts=alerts, predictions=predictions, guidance=guidance, review_log=log,
                  guideline_url=GUIDE if guidance else None)


def mount_safety(app, actor):
    router = APIRouter(tags=["synthetic safety review"])

    def handle(patient, request, change=None):
        try:
            return transact(patient, request, change)
        except EvidenceUnavailable:
            raise HTTPException(503, UNAVAILABLE) from None
        except (SQLAlchemyError, ValidationError):
            raise HTTPException(503, "Synthetic chart unavailable. Check data integrity.") from None

    def transact(patient, request, change):
        with store.workspace_transaction(change is not None, patient) as conn:
            roles = ("doctor", "clinician_reviewer")
            user = actor(request, patient, roles if change is not None else (*roles, "patient"))
            if request.state.user["role"] == "doctor":
                from .patient_access import access_allowed
                required = ["records:read"]
                if isinstance(change, Course):
                    required.append("medications:manage")
                for scope in required:
                    allowed, grant = access_allowed(user, "doctor", patient, scope)
                    if not allowed or str(grant) != request.state.patient_access_event.get("grant_id"):
                        raise HTTPException(403, "Additional patient authorization required.")
            chart = read_chart(conn, patient)
            if chart is None:
                raise HTTPException(404, "No synthetic chart.")
            clinician = request.state.user["role"] in roles
            if isinstance(change, Review):
                current = report(conn, patient, chart, True)
                if not any(a.alert_id == change.alert_id and a.revision == change.revision
                           for a in current.alerts):
                    raise HTTPException(409, "Stale or unavailable finding. Refresh the report.")
                conn.execute(text("""INSERT INTO medtwin_clinician_reviews
                  (patient_id,alert_id,revision,actor,decision,reason)
                  VALUES (:p,:alert_id,:revision+1,:actor,:decision,:reason)"""),
                  dict(p=patient, actor=user, **change.model_dump()))
            elif change is not None:
                change.source = "synthetic clinician entry"
                if isinstance(change, Observation):
                    field, dates = "observations", [change.measured]
                elif isinstance(change, Symptom):
                    field, dates = "symptoms", [change.onset_day]
                else:
                    field, dates = "medications", [change.started, change.stopped]
                if any(day and day > chart.as_of for day in dates):
                    raise HTTPException(422, "Entry is later than the snapshot.")
                insert_row(conn, patient, field, change)
                chart = read_chart(conn, patient)
                capture(conn, patient, chart)
            if change is not None:
                workspace.audit_mutation(request, conn)
            return report(conn, patient, chart, clinician)

    @router.get(BASE)
    def get_report(patient_id: str, request: Request) -> Report:
        return handle(patient_id, request)

    @router.post(BASE + "/entries")
    def add_entry(patient_id: str, request: Request, entry: Course | Symptom | Observation) -> Report:
        return handle(patient_id, request, entry)

    @router.post(BASE + "/reviews")
    def record_review(patient_id: str, request: Request, review: Review) -> Report:
        return handle(patient_id, request, review)

    app.include_router(router)
