"""Patient-owned profiles, clinician verification, consent grants and notifications."""

import json
import re
from hashlib import sha256
from secrets import token_urlsafe
from datetime import datetime, timezone
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app import workspace
from app.postgres_store import state_connection


Scope = Literal[
    "records:read", "documents:review", "clinical_notes:write",
    "clinical_records:amend", "medications:manage",
]
router = APIRouter(tags=["patient-owned access"])
USERNAME_PATTERN = re.compile(r"[a-z0-9][a-z0-9._-]{2,63}\Z")


class RegistrationInput(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=12, max_length=256)
    display_name: str = Field(min_length=1, max_length=120)
    jurisdiction: str | None = Field(default=None, min_length=1, max_length=120)


class AccessRequestInput(BaseModel):
    patient_public_id: UUID | None = None
    sharing_challenge: str | None = Field(default=None, min_length=32, max_length=128)
    scopes: list[Scope] = Field(min_length=1, max_length=5)

    @model_validator(mode="after")
    def one_patient_reference(self):
        if (self.patient_public_id is None) == (self.sharing_challenge is None):
            raise ValueError("Provide exactly one patient reference.")
        if len(set(self.scopes)) != len(self.scopes):
            raise ValueError("Scopes must be unique.")
        return self


class DecisionInput(BaseModel):
    approved: bool
    scopes: list[Scope] | None = Field(default=None, min_length=1, max_length=5)

    @model_validator(mode="after")
    def consistent_decision(self):
        if self.approved != (self.scopes is not None):
            raise ValueError("Approved requests require scopes; denied requests must omit them.")
        if self.scopes is not None and len(set(self.scopes)) != len(self.scopes):
            raise ValueError("Scopes must be unique.")
        return self


class PreferenceInput(BaseModel):
    access_notifications: Literal["every_access", "daily_summary", "off"]


class ProfileUpdate(BaseModel):
    model_config = {"extra": "forbid"}
    display_name: str = Field(min_length=1, max_length=100)


class VerificationInput(BaseModel):
    model_config = {"extra": "forbid"}
    status: Literal["verified", "suspended", "rejected"]
    verification_reference: str | None = Field(default=None, max_length=200)


def _require_auth() -> None:
    if not workspace.AUTH_ENABLED:
        raise HTTPException(404, "Patient-owned access requires authenticated PostgreSQL storage.")


def _actor(request: Request, role: str | None = None) -> str:
    _require_auth()
    user = getattr(request.state, "user", None)
    if user is None or (role is not None and user["role"] != role):
        raise HTTPException(403, "This action is unavailable for this account.")
    return user["username"]


def _owned_patient(connection, username: str):
    row = connection.execute(text("""
        SELECT o.patient_id, o.public_id, p.profile
        FROM medtwin_patient_owners o
        JOIN medtwin_patients p USING (patient_id)
        WHERE o.username = :username
    """), {"username": username}).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, "Patient profile was not found.")
    return row


def _verified_doctor(connection, username: str) -> bool:
    return connection.execute(text("""
        SELECT EXISTS (
            SELECT 1 FROM medtwin_doctor_verifications
            WHERE username = :username AND status = 'verified'
        )
    """), {"username": username}).scalar_one()


def verified_doctor(username: str) -> bool:
    with state_connection() as connection:
        return _verified_doctor(connection, username)


def is_patient_owned(patient_id: str) -> bool:
    with state_connection() as connection:
        return connection.execute(text("""
            SELECT EXISTS (
                SELECT 1 FROM medtwin_patient_owners WHERE patient_id = :patient
            )
        """), {"patient": patient_id}).scalar_one()


def _access_event(connection, *, actor: str, patient_id: str | None, action: str,
                  category: str, outcome: str, status_code: int,
                  grant_id: UUID | None = None, notify: bool = False,
                  details: dict | None = None) -> UUID:
    event_id = uuid4()
    connection.execute(text("""
        INSERT INTO medtwin_access_events
            (event_id, actor_username, patient_id, grant_id, action, resource_category, outcome, status_code, details)
        VALUES (:event_id, :actor, :patient, :grant, :action, :category, :outcome, :status, CAST(:details AS jsonb))
    """), {"event_id": event_id, "actor": actor, "patient": patient_id, "grant": grant_id,
          "action": action, "category": category, "outcome": outcome, "status": status_code,
          "details": json.dumps(details or {})})
    if notify and patient_id is not None:
        owner = connection.execute(text("""
            SELECT o.username FROM medtwin_patient_owners o
            WHERE o.patient_id = :patient AND o.username <> :actor
        """), {"patient": patient_id, "actor": actor}).scalar_one_or_none()
        if owner is not None:
            preference = connection.execute(text("""
                SELECT access_notifications FROM medtwin_notification_preferences
                WHERE patient_username = :owner
            """), {"owner": owner}).scalar_one_or_none() or "every_access"
            if preference != "off":
                connection.execute(text("""
                    INSERT INTO medtwin_notification_outbox
                        (notification_id, event_id, patient_username, dedupe_key)
                    VALUES (:notification, :event, :owner, :dedupe)
                    ON CONFLICT (event_id, patient_username) DO NOTHING
                """), {"notification": uuid4(), "event": event_id, "owner": owner,
                      "dedupe": str(event_id)})
    return event_id


def _grant(connection, username: str, patient_id: str, scope: str | None):
    params = {"doctor": username, "patient": patient_id}
    scope_predicate = ""
    if scope is not None:
        params["scope"] = scope
        scope_predicate = "AND :scope = ANY(g.scopes)"
    return connection.execute(text(f"""
        SELECT g.grant_id
        FROM medtwin_access_grants g
        JOIN medtwin_doctor_verifications d ON d.username = g.doctor_username
        JOIN medtwin_users u ON u.username = g.doctor_username AND u.role = 'doctor'
        WHERE g.doctor_username = :doctor AND g.patient_id = :patient
          AND g.status = 'active' AND g.expires_at > clock_timestamp()
          AND d.status = 'verified' {scope_predicate}
        FOR SHARE OF g, d
    """), params).scalar_one_or_none()


def grant_scope_for_request(method: str, path: str) -> str | None:
    encounters = "/digital-twin/{patient_id}/experimental-encounters"
    if method == "POST" and path in {encounters, encounters + "/{encounter_id}/revisions"}:
        return "clinical_records:amend"
    if path in ("/digital-twin/{patient_id}/experimental-medication-screen",
                "/digital-twin/{patient_id}/experimental-medication-screen/{analysis_id}"):
        return "medications:manage"
    if method == "POST" and path == "/digital-twin/{patient_id}/experimental-ecg":
        return "clinical_records:amend"
    ecg_reviews = "/digital-twin/{patient_id}/experimental-ecg/{analysis_id}/reviews"
    if path == ecg_reviews:
        return "clinical_records:amend" if method == "POST" else "records:read"
    if path.startswith("/digital-twin/{patient_id}/experimental-"):
        return "records:read"
    if path == "/v2/patients/{patient_id}/research/heart-benchmark":
        return None
    if path.startswith("/predict/") or path.startswith("/predictions/"):
        return None
    if path == "/digital-twin/{patient_id}/medications":
        return "medications:manage"
    if (method, path) == ("POST", "/digital-twin/{patient_id}/medications/checks"):
        return "clinical_records:amend"
    if path.startswith("/digital-twin/") and "medication" in path:
        return "records:read"
    if method == "GET" and path in workspace.PATIENT_READS:
        return "records:read"
    if (method, path) == ("GET", "/digital-twin/{patient_id}/export"):
        return "records:read"
    if (method, path) in workspace.CLINICIAN_ROUTES:
        if path.endswith("/medical-history/entries") or path.endswith("/medical-history/consultations"):
            return "clinical_notes:write"
        if path.endswith("/medical-history/patient-reports"):
            return "clinical_notes:write"
        return "clinical_records:amend"
    if (method, path) in workspace.DOCUMENT_ROUTES:
        if method == "GET" and path in {
            "/v2/patients/{patient_id}/clinician-report",
            "/v2/patients/{patient_id}/longitudinal-evidence",
            workspace.MEDICAL_FILE_PREFIX,
            workspace.MEDICAL_FILE_PREFIX + "/{file_id}",
            workspace.MEDICAL_FILE_PREFIX + "/{file_id}/status",
            workspace.MEDICAL_FILE_PREFIX + "/{file_id}/original",
            workspace.DOCUMENT_PREFIX + "/{document_id}",
            workspace.DOCUMENT_PREFIX + "/{document_id}/original",
        }:
            return "records:read"
        return "documents:review"
    return None


def patient_document_route_allowed(method: str, path: str) -> bool:
    if (method, path) in {
        ("POST", workspace.DOCUMENT_PREFIX),
        ("GET", workspace.DOCUMENT_PREFIX + "/{document_id}"),
        ("GET", workspace.DOCUMENT_PREFIX + "/{document_id}/original"),
        ("POST", workspace.MEDICAL_FILE_PREFIX),
        ("GET", workspace.MEDICAL_FILE_PREFIX),
        ("POST", workspace.MEDICAL_FILE_PREFIX + "/batch"),
        ("GET", workspace.MEDICAL_FILE_PREFIX + "/{file_id}"),
        ("GET", workspace.MEDICAL_FILE_PREFIX + "/{file_id}/status"),
        ("GET", workspace.MEDICAL_FILE_PREFIX + "/{file_id}/original"),
    }:
        return True
    return False


def access_allowed(username: str, role: str, patient_id: str, scope: str | None) -> tuple[bool, UUID | None]:
    with state_connection() as connection:
        owner = connection.execute(text("""
            SELECT EXISTS (SELECT 1 FROM medtwin_patient_owners
                           WHERE username = :username AND patient_id = :patient)
        """), {"username": username, "patient": patient_id}).scalar_one()
        if role == "patient":
            return bool(owner), None
        if owner:
            return False, None
        grant_id = _grant(connection, username, patient_id, scope)
        return grant_id is not None, grant_id


def record_request_event(request: Request, status_code: int) -> bool:
    access = getattr(request.state, "patient_access_event", None)
    if access is None:
        return True
    outcome = "allowed" if status_code < 400 else "denied"
    with state_connection(write=True) as connection:
        active_grant = None
        patient_id = access["patient_id"]
        actor = access["username"]
        if outcome == "allowed" and access.get("grant_required") and access["role"] == "doctor":
            active_grant = _grant(connection, actor, patient_id, access["scope"])
            if active_grant is None or (access.get("grant_id") and str(active_grant) != access["grant_id"]):
                outcome = "denied"
                status_code = 403
        _access_event(connection, actor=actor, patient_id=patient_id,
                      action=access["action"], category=access["category"],
                      outcome=outcome, status_code=status_code, grant_id=active_grant,
                      notify=outcome == "allowed" and access["role"] == "doctor",
                      details={"scope": access["scope"]} if access["scope"] else None)
    return outcome == "allowed"


def _new_session(connection, username: str, request: Request, response: Response) -> str:
    token = token_urlsafe(32)
    old = request.cookies.get(workspace.COOKIE)
    connection.execute(text("""
        DELETE FROM medtwin_sessions
        WHERE expires_at <= clock_timestamp() OR session_digest = :old
    """), {"old": workspace.session_digest(old) if old else None})
    connection.execute(text("""
        INSERT INTO medtwin_sessions (session_digest, username, expires_at)
        VALUES (:digest, :username, clock_timestamp() + interval '8 hours')
    """), {"digest": workspace.session_digest(token), "username": username})
    response.set_cookie(workspace.COOKIE, token, max_age=8 * 3600, httponly=True,
                        secure=workspace.COOKIE_SECURE, samesite="strict")
    response.headers["Cache-Control"] = "no-store"
    return token


def _register(payload: RegistrationInput, request: Request, response: Response, *, patient: bool):
    _require_auth()
    username = payload.username.strip().lower()
    display_name = payload.display_name.strip()
    jurisdiction = payload.jurisdiction.strip() if payload.jurisdiction else None
    if not USERNAME_PATTERN.fullmatch(username) or not display_name:
        raise HTTPException(422, "Use a valid account name and display name.")
    if not patient and not jurisdiction:
        raise HTTPException(422, "Doctor registration requires a jurisdiction.")
    workspace.admit_login(request.client.host if request.client else "unknown", username)
    salt = token_urlsafe(32)
    salt_hex = sha256(salt.encode()).hexdigest()
    digest = workspace.password_digest(payload.password, salt_hex)
    public_id = uuid4()
    patient_id = f"patient_{uuid4().hex}" if patient else None
    try:
        with workspace.workspace_transaction(write=True, patient_id=patient_id) as connection:
            connection.execute(text("""
                INSERT INTO medtwin_users (username, role, password_salt, password_digest)
                VALUES (:username, :role, :salt, :digest)
            """), {"username": username, "role": "patient" if patient else "doctor",
                  "salt": salt_hex, "digest": digest})
            if patient:
                profile = {
                    "patient_id": patient_id,
                    "display_name": display_name,
                    "age": None,
                    "sex": "not_recorded",
                    "notes": None,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
                connection.execute(text("""
                    INSERT INTO medtwin_patients (patient_id, profile, twin)
                    VALUES (:patient, CAST(:profile AS jsonb), CAST(:twin AS jsonb))
                """), {"patient": patient_id, "profile": json.dumps(profile),
                      "twin": None})
                connection.execute(text("""
                    INSERT INTO medtwin_patient_owners (patient_id, username, public_id)
                    VALUES (:patient, :username, :public_id)
                """), {"patient": patient_id, "username": username, "public_id": public_id})
            else:
                connection.execute(text("""
                    INSERT INTO medtwin_doctor_verifications
                        (username, status, display_name, jurisdiction)
                    VALUES (:username, 'pending', :display, :jurisdiction)
                """), {"username": username, "display": display_name, "jurisdiction": jurisdiction})
            connection.execute(text("""
                INSERT INTO medtwin_access_audit (username, action, patient_id, status)
                VALUES (:username, 'sign_up', :patient, 201)
            """), {"username": username, "patient": patient_id})
            if patient:
                _access_event(connection, actor=username, patient_id=patient_id, action="patient_registration",
                              category="access_control", outcome="completed", status_code=201)
            _new_session(connection, username, request, response)
    except IntegrityError as error:
        constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
        if constraint != "medtwin_users_pkey":
            raise
        response.delete_cookie(workspace.COOKIE, httponly=True, secure=workspace.COOKIE_SECURE, samesite="strict")
        raise HTTPException(409, "That account name is unavailable.") from None
    return {"username": username, "role": "patient" if patient else "doctor",
            "verification_status": None if patient else "pending"}


@router.post("/auth/register/patient", status_code=201)
def register_patient(payload: RegistrationInput, request: Request, response: Response):
    return _register(payload, request, response, patient=True)


@router.post("/auth/register/doctor", status_code=201)
def register_doctor(payload: RegistrationInput, request: Request, response: Response):
    return _register(payload, request, response, patient=False)


@router.get("/v2/me/profile")
def my_profile(request: Request):
    username = _actor(request, "patient")
    with state_connection() as connection:
        row = _owned_patient(connection, username)
    return {"patient_id": row["patient_id"], "public_id": row["public_id"],
            "profile": row["profile"]}


@router.patch("/v2/me/profile")
def update_my_profile(payload: ProfileUpdate, request: Request):
    username = _actor(request, "patient")
    display_name = payload.display_name.strip()
    if not display_name:
        raise HTTPException(422, "Display name must not be blank.")
    with workspace.workspace_transaction(write=True) as connection:
        patient = _owned_patient(connection, username)
        updated = connection.execute(text("""
            UPDATE medtwin_patients
            SET profile = jsonb_set(profile, '{display_name}', to_jsonb(CAST(:name AS text)), true),
                twin = CASE WHEN twin IS NULL THEN NULL
                    ELSE jsonb_set(twin, '{patient,display_name}', to_jsonb(CAST(:name AS text)), true)
                    END
            WHERE patient_id = :patient
            RETURNING profile
        """), {"name": display_name, "patient": patient["patient_id"]}).scalar_one()
        _access_event(connection, actor=username, patient_id=patient["patient_id"],
                      action="patient_profile_updated", category="health_profile",
                      outcome="completed", status_code=200)
        connection.execute(text("""
            INSERT INTO medtwin_access_audit (username, action, patient_id, status)
            VALUES (:actor, 'patient_profile_updated', :patient, 200)
        """), {"actor": username, "patient": patient["patient_id"]})
    return {"patient_id": patient["patient_id"], "public_id": patient["public_id"],
            "profile": updated}


@router.get("/v2/doctors/me/status")
def doctor_status(request: Request):
    username = _actor(request, "doctor")
    with state_connection() as connection:
        row = connection.execute(text("""
            SELECT status, display_name, jurisdiction, submitted_at, decided_at
            FROM medtwin_doctor_verifications WHERE username = :username
        """), {"username": username}).mappings().one_or_none()
    if row is None:
        raise HTTPException(404, "Doctor verification record was not found.")
    return dict(row)


@router.put("/v2/admin/doctors/{doctor_username}/verification")
def verify_doctor(doctor_username: str, payload: VerificationInput, request: Request):
    actor = _actor(request, "administrator")
    status = payload.status
    reference = payload.verification_reference
    with workspace.workspace_transaction(write=True) as connection:
        changed = connection.execute(text("""
            UPDATE medtwin_doctor_verifications
            SET status = :status, decided_by = :actor, decided_at = clock_timestamp(),
                verification_reference = :reference
            WHERE username = :doctor
            RETURNING username
        """), {"status": status, "actor": actor, "reference": reference,
              "doctor": doctor_username}).scalar_one_or_none()
        if changed is None:
            raise HTTPException(404, "Doctor verification record was not found.")
        _access_event(connection, actor=actor, patient_id=None, action="doctor_verification",
                      category="access_control", outcome="completed", status_code=200,
                      details={"doctor_username": doctor_username, "status": status})
        connection.execute(text("""
            INSERT INTO medtwin_access_audit (username, action, status)
            VALUES (:actor, 'doctor_verification', 200)
        """), {"actor": actor})
    return {"username": doctor_username, "status": status}


@router.post("/v2/doctors/access-requests", status_code=201)
def request_access(payload: AccessRequestInput, request: Request):
    username = _actor(request, "doctor")
    with workspace.workspace_transaction(write=True) as connection:
        if not _verified_doctor(connection, username):
            raise HTTPException(403, "Doctor verification is required before requesting patient access.")
        if payload.patient_public_id is not None:
            patient_id = connection.execute(text("""
                SELECT patient_id FROM medtwin_patient_owners WHERE public_id = :public_id
            """), {"public_id": payload.patient_public_id}).scalar_one_or_none()
        else:
            challenge_hash = sha256(payload.sharing_challenge.encode()).hexdigest()
            patient_id = connection.execute(text("""
                UPDATE medtwin_sharing_challenges
                SET consumed_at = clock_timestamp()
                WHERE challenge_digest = :digest AND consumed_at IS NULL
                  AND expires_at > clock_timestamp()
                RETURNING patient_id
            """), {"digest": challenge_hash}).scalar_one_or_none()
        if patient_id is None:
            raise HTTPException(404, "Patient reference was not found or has expired.")
        active = connection.execute(text("""
            SELECT 1 FROM medtwin_access_grants
            WHERE patient_id = :patient AND doctor_username = :doctor
              AND status = 'active' AND expires_at > clock_timestamp()
        """), {"patient": patient_id, "doctor": username}).scalar_one_or_none()
        if active:
            raise HTTPException(409, "An active patient-approved grant already exists.")
        connection.execute(text("""
            UPDATE medtwin_access_grants SET status = 'expired'
            WHERE patient_id = :patient AND doctor_username = :doctor
              AND status = 'active' AND expires_at <= clock_timestamp()
        """), {"patient": patient_id, "doctor": username})
        request_id = uuid4()
        try:
            connection.execute(text("""
                INSERT INTO medtwin_access_requests
                    (request_id, patient_id, doctor_username, requested_scopes, status)
                VALUES (:id, :patient, :doctor, :scopes, 'pending')
            """), {"id": request_id, "patient": patient_id, "doctor": username,
                  "scopes": list(payload.scopes)})
        except IntegrityError as error:
            constraint = getattr(getattr(error.orig, "diag", None), "constraint_name", None)
            if constraint != "medtwin_access_requests_one_pending":
                raise
            raise HTTPException(409, "A pending access request already exists.") from None
        _access_event(connection, actor=username, patient_id=patient_id, action="access_request",
                      category="access_control", outcome="completed", status_code=201, notify=True,
                      details={"requested_scopes": list(payload.scopes)})
    return {"request_id": request_id, "status": "pending", "scopes": payload.scopes}


@router.get("/v2/doctors/access-requests")
def doctor_access_requests(request: Request):
    username = _actor(request, "doctor")
    with state_connection() as connection:
        if not _verified_doctor(connection, username):
            raise HTTPException(403, "Verified doctor status is required.")
        rows = connection.execute(text("""
            SELECT r.request_id, o.public_id AS patient_public_id,
                   r.requested_scopes AS scopes, r.status, r.requested_at, r.responded_at
            FROM medtwin_access_requests r
            JOIN medtwin_patient_owners o USING (patient_id)
            WHERE r.doctor_username = :username ORDER BY r.requested_at DESC LIMIT 100
        """), {"username": username}).mappings().all()
    return [dict(row) for row in rows]


@router.get("/v2/me/access-requests")
def patient_access_requests(request: Request):
    username = _actor(request, "patient")
    with state_connection() as connection:
        patient = _owned_patient(connection, username)
        rows = connection.execute(text("""
            SELECT r.request_id, r.requested_scopes AS scopes, r.status, r.requested_at,
                   d.display_name AS doctor_name, d.jurisdiction
            FROM medtwin_access_requests r
            JOIN medtwin_doctor_verifications d ON d.username = r.doctor_username
            WHERE r.patient_id = :patient ORDER BY r.requested_at DESC LIMIT 100
        """), {"patient": patient["patient_id"]}).mappings().all()
    return [dict(row) for row in rows]


@router.post("/v2/me/access-requests/{request_id}/decision")
def decide_access(request_id: UUID, payload: DecisionInput, request: Request):
    username = _actor(request, "patient")
    with workspace.workspace_transaction(write=True) as connection:
        patient = _owned_patient(connection, username)
        row = connection.execute(text("""
            SELECT r.patient_id, r.doctor_username, r.requested_scopes, r.status
            FROM medtwin_access_requests r
            WHERE r.request_id = :request AND r.patient_id = :patient FOR UPDATE
        """), {"request": request_id, "patient": patient["patient_id"]}).mappings().one_or_none()
        if row is None:
            raise HTTPException(404, "Access request was not found.")
        if row["status"] != "pending":
            raise HTTPException(409, "Access request is no longer pending.")
        scopes = list(payload.scopes or [])
        if payload.approved and not set(scopes).issubset(set(row["requested_scopes"])):
            raise HTTPException(422, "Approved scopes must be a subset of requested scopes.")
        if payload.approved:
            grant_id = uuid4()
            connection.execute(text("""
                INSERT INTO medtwin_access_grants
                    (grant_id, patient_id, doctor_username, request_id, scopes, status, expires_at)
                VALUES (:grant, :patient, :doctor, :request, :scopes, 'active',
                        clock_timestamp() + interval '90 days')
            """), {"grant": grant_id, "patient": patient["patient_id"], "doctor": row["doctor_username"],
                  "request": request_id, "scopes": scopes})
            next_status = "approved"
        else:
            grant_id = None
            next_status = "denied"
        connection.execute(text("""
            UPDATE medtwin_access_requests
            SET status = :status, responded_at = clock_timestamp(), response_by = :actor
            WHERE request_id = :request
        """), {"status": next_status, "actor": username, "request": request_id})
        _access_event(connection, actor=username, patient_id=patient["patient_id"],
                      action="access_grant_approved" if payload.approved else "access_request_denied",
                      category="access_control", outcome="completed", status_code=200, grant_id=grant_id,
                      details={"approved_scopes": scopes})
        connection.execute(text("""
            INSERT INTO medtwin_access_audit (username, action, patient_id, status)
            VALUES (:actor, :action, :patient, 200)
        """), {"actor": username, "action": "access_grant_decision", "patient": patient["patient_id"]})
    return {"request_id": request_id, "status": next_status, "grant_id": grant_id, "scopes": scopes}


@router.get("/v2/me/grants")
def patient_grants(request: Request):
    username = _actor(request, "patient")
    with state_connection() as connection:
        patient = _owned_patient(connection, username)
        rows = connection.execute(text("""
            SELECT g.grant_id, d.display_name AS doctor_name, d.jurisdiction, g.scopes,
                   g.granted_at, g.expires_at,
                   CASE WHEN g.status = 'active' AND g.expires_at <= clock_timestamp()
                       THEN 'expired' ELSE g.status END AS status
            FROM medtwin_access_grants g
            JOIN medtwin_doctor_verifications d ON d.username = g.doctor_username
            WHERE g.patient_id = :patient ORDER BY g.granted_at DESC
        """), {"patient": patient["patient_id"]}).mappings().all()
    return [dict(row) for row in rows]


@router.get("/v2/doctors/grants")
def doctor_grants(request: Request):
    username = _actor(request, "doctor")
    with state_connection() as connection:
        if not _verified_doctor(connection, username):
            raise HTTPException(403, "Verified doctor status is required.")
        rows = connection.execute(text("""
            SELECT g.grant_id, g.patient_id, p.profile->>'display_name' AS patient_name,
                   g.scopes, g.granted_at, g.expires_at,
                   CASE WHEN g.status = 'active' AND g.expires_at <= clock_timestamp()
                       THEN 'expired' ELSE g.status END AS status
            FROM medtwin_access_grants g
            JOIN medtwin_patients p USING (patient_id)
            WHERE g.doctor_username = :doctor ORDER BY g.granted_at DESC
        """), {"doctor": username}).mappings().all()
    return [dict(row) for row in rows]


@router.post("/v2/me/grants/{grant_id}/revoke")
def revoke_grant(grant_id: UUID, request: Request):
    username = _actor(request, "patient")
    with workspace.workspace_transaction(write=True) as connection:
        patient = _owned_patient(connection, username)
        row = connection.execute(text("""
            UPDATE medtwin_access_grants
            SET status = 'revoked', revoked_at = clock_timestamp(), revoked_by = :actor
            WHERE grant_id = :grant AND patient_id = :patient AND status = 'active'
            RETURNING doctor_username
        """), {"actor": username, "grant": grant_id, "patient": patient["patient_id"]}).scalar_one_or_none()
        if row is None:
            raise HTTPException(404, "Active access grant was not found.")
        _access_event(connection, actor=username, patient_id=patient["patient_id"],
                      action="access_grant_revoked", category="access_control",
                      outcome="completed", status_code=200, grant_id=grant_id)
        connection.execute(text("""
            INSERT INTO medtwin_access_audit (username, action, patient_id, status)
            VALUES (:actor, 'access_grant_revoked', :patient, 200)
        """), {"actor": username, "patient": patient["patient_id"]})
    return {"grant_id": grant_id, "status": "revoked"}


@router.put("/v2/me/notification-preferences")
def set_notification_preferences(payload: PreferenceInput, request: Request):
    username = _actor(request, "patient")
    with workspace.workspace_transaction(write=True) as connection:
        connection.execute(text("""
            INSERT INTO medtwin_notification_preferences (patient_username, access_notifications)
            VALUES (:username, :preference)
            ON CONFLICT (patient_username) DO UPDATE SET
                access_notifications = excluded.access_notifications, updated_at = clock_timestamp()
        """), {"username": username, "preference": payload.access_notifications})
    return {"access_notifications": payload.access_notifications}


@router.get("/v2/me/notifications")
def patient_notifications(request: Request, limit: int = 50):
    username = _actor(request, "patient")
    if not 1 <= limit <= 100:
        raise HTTPException(422, "Limit must be between 1 and 100.")
    with state_connection() as connection:
        preference = connection.execute(text("""
            SELECT access_notifications FROM medtwin_notification_preferences
            WHERE patient_username = :username
        """), {"username": username}).scalar_one_or_none() or "every_access"
        rows = connection.execute(text("""
            SELECT n.notification_id, e.occurred_at, e.actor_username,
                   d.display_name AS doctor_name, e.action, e.resource_category,
                   e.outcome, r.read_at
            FROM medtwin_notification_outbox n
            JOIN medtwin_access_events e USING (event_id)
            LEFT JOIN medtwin_doctor_verifications d ON d.username = e.actor_username
            LEFT JOIN medtwin_notification_receipts r
              ON r.notification_id = n.notification_id AND r.patient_username = n.patient_username
            WHERE n.patient_username = :username
            ORDER BY e.occurred_at DESC LIMIT :limit
        """), {"username": username, "limit": limit}).mappings().all()
    if preference == "daily_summary":
        days = {}
        for row in rows:
            day = row["occurred_at"].date().isoformat()
            days[day] = days.get(day, 0) + 1
        return {"mode": preference, "items": [{"date": day, "access_count": count}
                                                for day, count in sorted(days.items(), reverse=True)]}
    return {"mode": preference, "items": [
        {"notification_id": row["notification_id"], "occurred_at": row["occurred_at"],
         "doctor_name": row["doctor_name"] or "Verified clinician",
         "action": row["action"], "resource_category": row["resource_category"],
         "outcome": row["outcome"], "read_at": row["read_at"]}
        for row in rows
    ]}


@router.post("/v2/me/notifications/{notification_id}/read")
def mark_notification_read(notification_id: UUID, request: Request):
    username = _actor(request, "patient")
    with workspace.workspace_transaction(write=True) as connection:
        found = connection.execute(text("""
            SELECT 1 FROM medtwin_notification_outbox
            WHERE notification_id = :notification AND patient_username = :username
        """), {"notification": notification_id, "username": username}).scalar_one_or_none()
        if found is None:
            raise HTTPException(404, "Notification was not found.")
        connection.execute(text("""
            INSERT INTO medtwin_notification_receipts (notification_id, patient_username)
            VALUES (:notification, :username) ON CONFLICT DO NOTHING
        """), {"notification": notification_id, "username": username})
    return {"notification_id": notification_id, "read": True}


@router.post("/v2/me/sharing-challenges")
def create_sharing_challenge(request: Request):
    username = _actor(request, "patient")
    raw = token_urlsafe(32)
    with workspace.workspace_transaction(write=True) as connection:
        patient = _owned_patient(connection, username)
        connection.execute(text("""
            INSERT INTO medtwin_sharing_challenges (challenge_digest, patient_id, expires_at)
            VALUES (:digest, :patient, clock_timestamp() + interval '5 minutes')
        """), {"digest": sha256(raw.encode()).hexdigest(), "patient": patient["patient_id"]})
    return {"challenge": raw, "expires_in_seconds": 300}


@router.get("/v2/me/access-events")
def patient_access_events(request: Request, limit: int = 100):
    username = _actor(request, "patient")
    if not 1 <= limit <= 200:
        raise HTTPException(422, "Limit must be between 1 and 200.")
    with state_connection() as connection:
        patient = _owned_patient(connection, username)
        rows = connection.execute(text("""
            SELECT e.event_id, e.occurred_at, e.actor_username, d.display_name AS doctor_name,
                   e.action, e.resource_category, e.outcome, e.status_code
            FROM medtwin_access_events e
            LEFT JOIN medtwin_doctor_verifications d ON d.username = e.actor_username
            WHERE e.patient_id = :patient
            ORDER BY e.occurred_at DESC LIMIT :limit
        """), {"patient": patient["patient_id"], "limit": limit}).mappings().all()
    return [dict(row) for row in rows]
