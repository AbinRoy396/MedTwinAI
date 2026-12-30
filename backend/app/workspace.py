"""Optional access controls for the synthetic PostgreSQL workspace."""

import os
from contextvars import ContextVar
from datetime import datetime
import re
from hashlib import scrypt, sha256
from hmac import compare_digest
from ipaddress import ip_address, ip_network
from secrets import token_hex, token_urlsafe
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import text
from starlette.concurrency import run_in_threadpool

from app.config import get_settings
from app.database import engine
from app.postgres_store import read_twin, state_connection, workspace_transaction

LOCAL_DEVELOPMENT = os.getenv("MEDTWIN_LOCAL_DEVELOPMENT") == "1"
AUTH_ENABLED = os.getenv("MEDTWIN_AUTH", "1") != "0"
if not AUTH_ENABLED and not LOCAL_DEVELOPMENT:
    raise RuntimeError("Disabling workspace sign-in requires explicit local development mode.")
if AUTH_ENABLED and os.getenv("MEDTWIN_STORAGE", "postgres") != "postgres":
    raise RuntimeError("Workspace sign-in requires PostgreSQL.")
if AUTH_ENABLED and "*" in get_settings().cors_origins:
    raise RuntimeError("Workspace sign-in requires explicit allowed origins.")
COOKIE = "medtwin_session"
COOKIE_SECURE = os.getenv("MEDTWIN_AUTH_COOKIE_SECURE", "1") == "1"
CONTAINER_BIND = os.getenv("MEDTWIN_CONTAINER_BIND") == "1"
CONTAINER_PEER_NETWORKS = tuple(map(ip_network, ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")))
ROLES = ("administrator", "clinician_reviewer", "researcher", "patient", "doctor")
router = APIRouter(prefix="/auth", tags=["workspace access"])
current_request: ContextVar[Request | None] = ContextVar("current_workspace_request", default=None)
ResearchPurpose = Literal["longitudinal_measurements"]
RESEARCH_PURPOSE = "longitudinal_measurements"
DOCUMENT_PREFIX = "/v2/patients/{patient_id}/documents"
MEDICAL_FILE_PREFIX = "/v2/patients/{patient_id}/medical-files"
DOCUMENT_ROUTES = {
    ("POST", DOCUMENT_PREFIX + "/{document_id}/extraction/run"),
    ("POST", "/v2/patients/{patient_id}/research/heart-benchmark"),
    ("GET", "/v2/patients/{patient_id}/longitudinal-evidence"),
    ("GET", "/v2/patients/{patient_id}/clinician-report"),
    ("GET", DOCUMENT_PREFIX + "/{document_id}/scan-associations"),
    ("POST", DOCUMENT_PREFIX + "/{document_id}/scan-associations/reviews"),
    ("POST", DOCUMENT_PREFIX + "/{document_id}/extraction"),
    ("POST", MEDICAL_FILE_PREFIX + "/{file_id}/extraction"),
    ("GET", DOCUMENT_PREFIX + "/{document_id}/extraction/text"),
    ("GET", DOCUMENT_PREFIX + "/{document_id}/candidates/{candidate_id}"),
    ("POST", DOCUMENT_PREFIX + "/{document_id}/reviews/{review_id}/publication"),
    ("POST", MEDICAL_FILE_PREFIX),
    ("GET", MEDICAL_FILE_PREFIX),
    ("POST", MEDICAL_FILE_PREFIX + "/batch"),
    ("GET", MEDICAL_FILE_PREFIX + "/{file_id}"),
    ("GET", MEDICAL_FILE_PREFIX + "/{file_id}/status"),
    ("GET", MEDICAL_FILE_PREFIX + "/{file_id}/original"),
    ("POST", MEDICAL_FILE_PREFIX + "/{file_id}/flags"),
    ("POST", DOCUMENT_PREFIX),
    ("GET", DOCUMENT_PREFIX + "/{document_id}"),
    ("GET", DOCUMENT_PREFIX + "/{document_id}/original"),
    ("GET", DOCUMENT_PREFIX + "/{document_id}/candidates"),
    ("POST", DOCUMENT_PREFIX + "/{document_id}/reviews"),
}

PATIENT_READS = {
    "/patients/{patient_id}/safety",
    "/patients/{patient_id}/medical-history",
    "/patients/{patient_id}/medical-history/entries",
    "/patients/{patient_id}/medication-history",
    "/digital-twin/{patient_id}/activity",
    "/patients/{patient_id}", "/digital-twin/{patient_id}",
    "/digital-twin/{patient_id}/summary", "/digital-twin/{patient_id}/risk-trajectory/{condition}",
}
CLINICIAN_ROUTES = {
    ("GET", "/digital-twin/{patient_id}/experimental-v15"),
    ("POST", "/digital-twin/{patient_id}/experimental-v15"),
    ("POST", "/digital-twin/{patient_id}/experimental-v15/{run_id}/review"),
    ("GET", "/digital-twin/{patient_id}/experimental-medication-screen"),
    ("POST", "/digital-twin/{patient_id}/experimental-medication-screen"),
    ("GET", "/digital-twin/{patient_id}/experimental-medication-screen/{analysis_id}"),
    ("POST", "/digital-twin/{patient_id}/experimental-ecg"),
    ("GET", "/digital-twin/{patient_id}/experimental-ecg"),
    ("GET", "/digital-twin/{patient_id}/experimental-ecg/{analysis_id}"),
    ("GET", "/digital-twin/{patient_id}/experimental-ecg/{analysis_id}/classification"),
    ("GET", "/digital-twin/{patient_id}/experimental-ecg/{analysis_id}/reviews"),
    ("POST", "/digital-twin/{patient_id}/experimental-ecg/{analysis_id}/reviews"),
    ("POST", "/digital-twin/{patient_id}/experimental-forecast"),
    ("POST", "/digital-twin/{patient_id}/experimental-indicator-forecast"),
    ("POST", "/digital-twin/{patient_id}/experimental-simulation"),
    ("GET", "/digital-twin/{patient_id}/experimental-simulation"),
    ("GET", "/digital-twin/{patient_id}/experimental-simulation/{simulation_id}"),
    ("POST", "/digital-twin/{patient_id}/experimental-encounters"),
    ("GET", "/digital-twin/{patient_id}/experimental-encounters"),
    ("GET", "/digital-twin/{patient_id}/experimental-encounters/{encounter_id}/revisions"),
    ("GET", "/digital-twin/{patient_id}/experimental-encounters/{encounter_id}/evidence"),
    ("GET", "/digital-twin/{patient_id}/experimental-encounters/{encounter_id}/representation"),
    ("POST", "/digital-twin/{patient_id}/experimental-encounters/{encounter_id}/revisions"),
    ("POST", "/digital-twin/{patient_id}/experimental-encounters/{encounter_id}/snapshot"),
    ("POST", "/patients/{patient_id}/safety/entries"),
    ("POST", "/patients/{patient_id}/safety/reviews"),
    ("POST", "/patients/{patient_id}/medical-history/consultations"),
    ("POST", "/patients/{patient_id}/medical-history/entries"),
    ("POST", "/patients/{patient_id}/medical-history/patient-reports"),
    ("POST", "/digital-twin/{patient_id}/medications"),
    ("GET", "/digital-twin/{patient_id}/medication-summary/export"),
    ("GET", "/digital-twin/{patient_id}/export"),
    ("POST", "/digital-twin/{patient_id}/medications/assess"),
    ("GET", "/digital-twin/{patient_id}/medications/checks"),
    ("GET", "/digital-twin/{patient_id}/medications/context"),
    ("PATCH", "/digital-twin/{patient_id}/allergy-records/{index}"),
    ("POST", "/digital-twin/{patient_id}/medications/checks"),
    ("POST", "/predict/heart-disease"),
    ("POST", "/predict/diabetes"),
    ("POST", "/predict/chronic-kidney-disease"),
    ("POST", "/predict/liver-disease"),
    ("POST", "/predict/pneumonia"),
    ("POST", "/predictions/{prediction_id}/clinician-review"),
    ("POST", "/predictions/{prediction_id}/explanation"),
}


def password_digest(password: str, salt: str) -> str:
    return scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**15, r=8, p=1, maxmem=64 * 1024**2).hex()


def session_digest(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def _insert_audit(connection, username, action, patient_ids, status):
    connection.execute(text("""
        INSERT INTO medtwin_access_audit (username, action, patient_id, status)
        VALUES (:username, :action, :patient_id, :status)
    """), [
        {"username": username, "action": action, "patient_id": patient_id, "status": status}
        for patient_id in patient_ids
    ])


def audit(username: str | None, action: str, patient_ids: list[str | None], status: int) -> None:
    with engine.begin() as connection:
        _insert_audit(connection, username, action, patient_ids, status)


def audit_mutation(request: Request, connection=None) -> None:
    action = getattr(request.state, "audit_action", None)
    if not action:
        return
    patient_ids = getattr(request.state, "audit_patient_ids", None) or [request.state.patient_id]
    status = request.scope["route"].status_code or 200
    if connection is None:
        with state_connection(write=True) as active:
            _insert_audit(active, request.state.user["username"], action, patient_ids, status)
    else:
        _insert_audit(connection, request.state.user["username"], action, patient_ids, status)
    request.state.audit_in_mutation = True


def principal(token: str | None) -> dict[str, str] | None:
    if not token:
        return None
    with engine.connect() as connection:
        row = connection.execute(text("""
            SELECT username, role
            FROM medtwin_sessions JOIN medtwin_users USING (username)
            WHERE session_digest = :digest AND expires_at > now()
        """), {"digest": session_digest(token)}).mappings().one_or_none()
        return dict(row) if row is not None else None


def assigned_patients(user: dict[str, str]) -> set[str]:
    with state_connection() as connection:
        return set(connection.execute(text("""
            SELECT patient_id FROM medtwin_assignments WHERE username = :username
        """), user).scalars())


def recheck_patient_access(request: Request | None, patient_id: str | None) -> None:
    if request is None or patient_id is None:
        return
    user = request.state.user
    if user["role"] == "administrator":
        return
    with state_connection() as connection:
        assigned = connection.execute(text("""
            SELECT EXISTS (
                SELECT 1 FROM medtwin_assignments
                WHERE username = :username AND patient_id = :patient_id
            )
        """), {"username": user["username"], "patient_id": patient_id}).scalar_one()
        allowed = bool(assigned)
        if not allowed and user["role"] in {"patient", "doctor"}:
            from app import patient_access

            access = getattr(request.state, "patient_access_event", {})
            scope = access.get("scope")
            if user["role"] == "patient":
                allowed, _ = patient_access.access_allowed(user["username"], user["role"], patient_id, None)
            elif scope is not None:
                allowed, _ = patient_access.access_allowed(user["username"], user["role"], patient_id, scope)
    if not allowed:
        raise HTTPException(403, "Patient assignment is no longer active.")


def prediction_patient(prediction_id: str) -> str | None:
    with engine.connect() as connection:
        return connection.execute(text("""
            SELECT patient_id FROM medtwin_predictions WHERE prediction_id = :id
        """), {"id": prediction_id}).scalar_one_or_none()


REFERENCE_READS = frozenset({
    "/medications/scope", "/medications/search", "/medications/{drug_id}/references",
})


async def authorize(request: Request) -> None:
    path = request.scope["route"].path
    method = request.method
    document_route = (method, path) in DOCUMENT_ROUTES
    if document_route or method not in {"GET", "HEAD", "OPTIONS"}:
        origin = request.headers.get("origin")
        if origin is not None and origin != str(request.base_url).rstrip("/") and origin not in get_settings().cors_origins:
            raise HTTPException(403, "Request origin is not allowed.")
    if path in {"/research/models", "/research/models/{model_id}", "/research/inference/{model_id}"}:
        if origin := request.headers.get("origin"):
            if origin != str(request.base_url).rstrip("/") and origin not in get_settings().cors_origins:
                raise HTTPException(403, "Request origin is not allowed.")
        user = await run_in_threadpool(principal, request.cookies.get(COOKIE)) if AUTH_ENABLED else None
        if user is None:
            raise HTTPException(401, "Sign in to the workspace.")
        if user["role"] != "researcher":
            raise HTTPException(403, "This route requires the researcher role.")
        request.state.audit_action = f"{method} {path}"
        request.state.patient_id = None
        request.state.user = user
        return
    experimental = path.startswith("/digital-twin/{patient_id}/experimental-")
    if experimental and not AUTH_ENABLED:
        raise HTTPException(401, "Authenticated clinician required.")
    if not AUTH_ENABLED:
        if document_route or path in REFERENCE_READS or path.startswith("/patients/{patient_id}/safety"):
            raise HTTPException(401, "Sign in to the workspace.")
        if request.url.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise HTTPException(403, "Local development requires a loopback hostname.")
        try:
            peer = ip_address(request.client.host if request.client else "")
        except ValueError:
            raise HTTPException(403, "Local development requires a local connection.") from None
        if not (peer.is_loopback or (CONTAINER_BIND and any(peer in network for network in CONTAINER_PEER_NETWORKS))):
            raise HTTPException(403, "Local development requires a local connection.")
        return
    if path in {"/health", "/auth/login", "/auth/session",
                "/auth/register/patient", "/auth/register/doctor"}:
        return

    user = await run_in_threadpool(principal, request.cookies.get(COOKIE))
    patient_id = request.path_params.get("patient_id")
    if "prediction_id" in request.path_params and user is not None:
        patient_id = await run_in_threadpool(prediction_patient, request.path_params["prediction_id"])
    if method in {"POST", "PUT"} and patient_id is None and user is not None and request.headers.get("content-type", "").startswith("application/json"):
        try:
            payload = await request.json()
        except ValueError:
            raise HTTPException(422, "Invalid JSON.")
        if isinstance(payload, dict) and isinstance(payload.get("patient_id"), str):
            patient_id = payload["patient_id"]
    request.state.audit_action = f"{method} {path}"
    request.state.patient_id = patient_id
    if user is None:
        raise HTTPException(401, "Sign in to the workspace.")
    request.state.user = user
    role = user["role"]
    if experimental and role not in {"doctor", "clinician_reviewer"}:
        raise HTTPException(403, "Clinician required.")
    if method == "GET" and path in REFERENCE_READS:
        if role == "doctor":
            from app import patient_access
            if not await run_in_threadpool(patient_access.verified_doctor, user["username"]):
                raise HTTPException(403, "Verified doctor required.")
        if role not in {"doctor", "clinician_reviewer"}:
            raise HTTPException(403, "Clinician access required.")
        return
    phase20_routes = {
        "/v2/me/profile", "/v2/me/access-requests", "/v2/me/access-requests/{request_id}/decision",
        "/v2/me/grants", "/v2/me/grants/{grant_id}/revoke", "/v2/me/notification-preferences",
        "/v2/me/notifications", "/v2/me/notifications/{notification_id}/read",
        "/v2/me/sharing-challenges", "/v2/me/access-events",
        "/v2/doctors/me/status", "/v2/doctors/access-requests", "/v2/doctors/grants",
    }
    if path in phase20_routes:
        expected_role = "doctor" if path.startswith("/v2/doctors/") else "patient"
        if role != expected_role:
            raise HTTPException(403, "This action is unavailable for this account.")
        return
    if path == "/v2/admin/doctors/{doctor_username}/verification":
        if role != "administrator":
            raise HTTPException(403, "This action requires the administrator role.")
        return
    if path == "/v2/doctors/access-requests" and method == "POST":
        if role != "doctor":
            raise HTTPException(403, "This action requires a doctor account.")
        return
    if patient_id is not None and role in {"patient", "doctor", "clinician_reviewer"}:
        from app import patient_access

        scope = patient_access.grant_scope_for_request(method, path)
        category = (
            "documents" if path.startswith("/v2/patients/") else
            "medical_history" if "medical-history" in path else
            "digital_twin" if "digital-twin" in path else "health_profile"
        )
        request.state.patient_access_event = {
            "username": user["username"], "role": role, "patient_id": patient_id,
            "action": f"{method} {path}", "scope": scope, "category": category,
            "grant_required": False,
        }
    if document_route:
        if patient_id is None:
            raise HTTPException(403, "Patient-scoped access is required.")
        from app import patient_access

        if role not in {"patient", "doctor", "clinician_reviewer"}:
            raise HTTPException(403, "This route requires clinician or patient-scoped access.")
        if role == "patient":
            allowed = patient_access.patient_document_route_allowed(method, path)
            if not allowed:
                raise HTTPException(403, "Patient document review is not permitted.")
            authorized, grant_id = await run_in_threadpool(
                patient_access.access_allowed, user["username"], role, patient_id, None
            )
        elif role == "doctor":
            scope = patient_access.grant_scope_for_request(method, path)
            authorized, grant_id = (False, None) if scope is None else await run_in_threadpool(
                patient_access.access_allowed, user["username"], role, patient_id, scope
            )
            request.state.patient_access_event["grant_required"] = True
        elif role == "clinician_reviewer":
            authorized = patient_id in await run_in_threadpool(assigned_patients, user)
            grant_id = None
        else:
            authorized, grant_id = False, None
        if not authorized:
            raise HTTPException(404, "Patient not found.")
        request.state.patient_access_event["grant_id"] = str(grant_id) if grant_id else None
        return
    if path == "/auth/logout" and method == "POST":
        return
    research_route = path in {"/auth/research/patients", "/auth/research/patients/{research_id}"}
    if research_route:
        if role == "researcher" and method == "GET":
            return
        raise HTTPException(403, "This route requires the researcher role.")
    if role == "researcher":
        raise HTTPException(403, "Use the purpose-specific research view.")
    if role == "administrator":
        if patient_id is not None:
            from app import patient_access
            if await run_in_threadpool(patient_access.is_patient_owned, patient_id):
                raise HTTPException(403, "Patient-owned records require patient-approved access.")
        return
    if method == "GET" and path in {"/conditions", "/patients"}:
        if role == "clinician_reviewer":
            return
        raise HTTPException(403, "This account cannot list the clinical workspace.")
    permitted = (
        (method == "GET" and path in PATIENT_READS)
        or (role == "clinician_reviewer" and (method, path) in CLINICIAN_ROUTES)
        or (role == "doctor" and (method, path) in CLINICIAN_ROUTES)
        or (role == "patient" and (method, path) == (
            "POST", "/patients/{patient_id}/medical-history/patient-reports"
        ))
    )
    authorized = False
    if permitted and patient_id is not None:
        if role == "patient":
            authorized, _ = await run_in_threadpool(
                patient_access.access_allowed, user["username"], role, patient_id, None
            )
        elif role == "doctor":
            scope = patient_access.grant_scope_for_request(method, path)
            if scope is not None:
                authorized, grant_id = await run_in_threadpool(
                    patient_access.access_allowed, user["username"], role, patient_id, scope
                )
                request.state.patient_access_event["grant_required"] = True
                request.state.patient_access_event["grant_id"] = str(grant_id) if grant_id else None
        else:
            authorized = patient_id in await run_in_threadpool(assigned_patients, user)
    if not authorized:
        raise HTTPException(403, "You do not have access to this workspace action.")


async def audit_request(request: Request, call_next):
    token = current_request.set(request)
    try:
        response = await call_next(request)
    finally:
        current_request.reset(token)
    action = getattr(request.state, "audit_action", None)
    if action:
        user = getattr(request.state, "user", None)
        patient_ids = getattr(request.state, "audit_patient_ids", None) or [request.state.patient_id]
        if not getattr(request.state, "audit_in_mutation", False):
            await run_in_threadpool(audit, user["username"] if user else None, action, patient_ids, response.status_code)
        if getattr(request.state, "patient_access_event", None):
            from app.patient_access import record_request_event
            still_allowed = await run_in_threadpool(record_request_event, request, response.status_code)
            if not still_allowed and response.status_code < 400:
                from fastapi.responses import JSONResponse
                response = JSONResponse(
                    {"detail": "Patient access is no longer active."},
                    status_code=403,
                    headers={"Cache-Control": "no-store"},
                )
        response.headers["Cache-Control"] = "no-store"
    return response


class LoginInput(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


def admit_login(source: str, username: str) -> None:
    with engine.begin() as connection:
        attempts = connection.execute(text("""
            INSERT INTO medtwin_login_sources (source, window_started, attempts)
            VALUES (:source, now(), 1)
            ON CONFLICT (source) DO UPDATE SET
                attempts = CASE WHEN medtwin_login_sources.window_started > now() - interval '1 minute'
                    THEN LEAST(medtwin_login_sources.attempts + 1, 21) ELSE 1 END,
                window_started = CASE WHEN medtwin_login_sources.window_started > now() - interval '1 minute'
                    THEN medtwin_login_sources.window_started ELSE now() END
            RETURNING attempts
        """), {"source": source}).scalar_one()
    if attempts > 20:
        raise HTTPException(429, "Too many sign-in attempts from this source.")

    with engine.begin() as connection:
        failures = connection.execute(text("""
            INSERT INTO medtwin_login_accounts (username, failures, next_attempt, updated_at)
            VALUES (:username, 0, now() + interval '1 second', now())
            ON CONFLICT (username) DO UPDATE SET
                failures = CASE WHEN medtwin_login_accounts.updated_at < now() - interval '15 minutes'
                    THEN 0 ELSE medtwin_login_accounts.failures END,
                next_attempt = now() + interval '1 second',
                updated_at = now()
            WHERE medtwin_login_accounts.next_attempt <= now()
            RETURNING failures
        """), {"username": username}).scalar_one_or_none()
    if failures is None:
        raise HTTPException(429, "Try signing in again shortly.")


@router.get("/session")
def get_session(request: Request, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return {"enabled": AUTH_ENABLED, "user": principal(request.cookies.get(COOKIE)) if AUTH_ENABLED else None}


@router.post("/login")
def login(payload: LoginInput, request: Request, response: Response):
    if not AUTH_ENABLED:
        raise HTTPException(404, "Workspace sign-in is disabled.")
    username = payload.username.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", username):
        raise HTTPException(401, "Invalid sign-in credentials.")
    admit_login(request.client.host if request.client else "unknown", username)
    with engine.connect() as connection:
        user = connection.execute(text("""
            SELECT role, password_salt, password_digest FROM medtwin_users WHERE username = :username
        """), {"username": username}).mappings().one_or_none()
    digest = password_digest(payload.password, user["password_salt"] if user else "0" * 64)
    valid = compare_digest(digest, user["password_digest"] if user else "0" * 128) and user is not None
    with engine.begin() as connection:
        connection.execute(text("""
            UPDATE medtwin_login_accounts
            SET failures = CASE WHEN :valid THEN 0 ELSE LEAST(failures + 1, 6) END,
                next_attempt = CASE WHEN :valid THEN now()
                    ELSE now() + make_interval(secs => LEAST(60, 1 << LEAST(failures + 1, 6))) END,
                updated_at = now()
            WHERE username = :username
        """), {"username": username, "valid": valid})
        connection.execute(text("""
            INSERT INTO medtwin_access_audit (username, action, status)
            VALUES (:username, 'sign_in', :status)
        """), {"username": username, "status": 200 if valid else 401})
        if valid:
            token = token_urlsafe(32)
            old_token = request.cookies.get(COOKIE)
            connection.execute(text("""
                DELETE FROM medtwin_sessions WHERE expires_at <= now() OR session_digest = :old
            """), {"old": session_digest(old_token) if old_token else None})
            connection.execute(text("""
                INSERT INTO medtwin_sessions (session_digest, username, expires_at)
                VALUES (:digest, :username, now() + interval '8 hours')
            """), {"digest": session_digest(token), "username": username})
    if not valid:
        raise HTTPException(401, "Invalid sign-in credentials.")
    response.set_cookie(COOKIE, token, max_age=8 * 3600, httponly=True, secure=COOKIE_SECURE, samesite="strict")
    response.headers["Cache-Control"] = "no-store"
    return {"username": username, "role": user["role"]}


@router.post("/logout")
def logout(request: Request, response: Response):
    if AUTH_ENABLED:
        with engine.begin() as connection:
            connection.execute(text("DELETE FROM medtwin_sessions WHERE session_digest = :digest"), {
                "digest": session_digest(request.cookies[COOKIE]),
            })
    response.delete_cookie(COOKIE, httponly=True, secure=COOKIE_SECURE, samesite="strict")
    return {"signed_out": True}


class AssignmentInput(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    allowed: bool


@router.put("/patients/{patient_id}/assignments")
def set_assignment(patient_id: str, payload: AssignmentInput, request: Request):
    if not AUTH_ENABLED:
        raise HTTPException(404, "Workspace sign-in is disabled.")
    with workspace_transaction(write=True, patient_id=patient_id) as connection:
        params = {"patient_id": patient_id, "username": payload.username}
        if payload.allowed:
            inserted = connection.execute(text("""
                INSERT INTO medtwin_assignments (username, patient_id)
                SELECT u.username, p.patient_id FROM medtwin_users u CROSS JOIN medtwin_patients p
                WHERE u.username = :username AND p.patient_id = :patient_id
                ON CONFLICT DO NOTHING RETURNING username
            """), params).scalar_one_or_none()
            if inserted is None and not connection.execute(text("""
                SELECT 1 FROM medtwin_assignments WHERE username = :username AND patient_id = :patient_id
            """), params).scalar_one_or_none():
                raise HTTPException(404, "Patient or workspace account was not found.")
        else:
            connection.execute(text("""
                DELETE FROM medtwin_assignments WHERE username = :username AND patient_id = :patient_id
            """), params)
        audit_mutation(request, connection)
    return {"allowed": payload.allowed}


class ConsentInput(BaseModel):
    research_allowed: bool
    purpose: ResearchPurpose


@router.put("/patients/{patient_id}/research-consent")
def set_consent(patient_id: str, payload: ConsentInput, request: Request):
    if not AUTH_ENABLED:
        raise HTTPException(404, "Workspace sign-in is disabled.")
    with workspace_transaction(write=True, patient_id=patient_id) as connection:
        result = connection.execute(text("""
            INSERT INTO medtwin_research_consent (patient_id, allowed, recorded_by, purpose, research_id)
            SELECT patient_id, :allowed, :username, :purpose, :research_id FROM medtwin_patients WHERE patient_id = :patient_id
            ON CONFLICT (patient_id, purpose) DO UPDATE SET
                allowed = excluded.allowed, recorded_by = excluded.recorded_by, recorded_at = now()
            RETURNING patient_id
        """), {"patient_id": patient_id, "allowed": payload.research_allowed, "username": request.state.user["username"],
                  "purpose": payload.purpose, "research_id": uuid4()})
        if result.scalar_one_or_none() is None:
            raise HTTPException(404, "Patient was not found.")
        audit_mutation(request, connection)
    return {"research_allowed": payload.research_allowed, "purpose": payload.purpose}


class ResearchPatient(BaseModel):
    research_id: UUID


class ResearchMeasurement(BaseModel):
    name: Literal["heart_rate", "blood_pressure_systolic", "blood_pressure_diastolic", "oxygen_saturation"]
    value: float
    unit: Literal["bpm", "mmHg", "%"]
    day_from_first_measurement: int


class ResearchTimeline(ResearchPatient):
    purpose: ResearchPurpose = RESEARCH_PURPOSE
    measurements: list[ResearchMeasurement]


def _research_membership(connection, username: str, research_id: UUID | None = None):
    statement = """
        SELECT c.patient_id, c.research_id FROM medtwin_research_consent c
        JOIN medtwin_assignments a USING (patient_id)
        WHERE a.username = :username AND c.purpose = :purpose AND c.allowed
    """
    params = {"username": username, "purpose": RESEARCH_PURPOSE}
    if research_id is not None:
        statement += " AND c.research_id = :research_id"
        params["research_id"] = research_id
    return connection.execute(text(statement + " ORDER BY c.research_id"), params).all()


@router.get("/research/patients", response_model=list[ResearchPatient])
def list_research_patients(request: Request):
    if not AUTH_ENABLED:
        raise HTTPException(404, "Research access requires authentication.")
    with state_connection() as connection:
        records = _research_membership(connection, request.state.user["username"])
    request.state.audit_patient_ids = [record.patient_id for record in records]
    return [ResearchPatient(research_id=record.research_id) for record in records]


@router.get("/research/patients/{research_id}", response_model=ResearchTimeline)
def research_timeline(research_id: UUID, request: Request):
    if not AUTH_ENABLED:
        raise HTTPException(404, "Research access requires authentication.")
    username = request.state.user["username"]
    with state_connection() as connection:
        records = _research_membership(connection, username, research_id)
    if not records:
        raise HTTPException(403, "Research consent or assignment is unavailable.")
    patient_id = records[0].patient_id
    request.state.patient_id = patient_id
    with workspace_transaction(write=False, patient_id=patient_id) as connection:
        if not _research_membership(connection, username, research_id):
            raise HTTPException(403, "Research consent or assignment is no longer active.")
        stored = read_twin(patient_id) or {}
        allowed = {"heart_rate": "bpm", "blood_pressure_systolic": "mmHg",
                   "blood_pressure_diastolic": "mmHg", "oxygen_saturation": "%"}
        accepted_units = {name: {unit} for name, unit in allowed.items()}
        accepted_units["heart_rate"].add("/min")
        measurements = sorted(
            (datetime.fromisoformat(item["measured_at"]), item["vital_type"], item["value"])
            for item in stored.get("vital_signs", [])
            if item.get("unit") in accepted_units.get(item.get("vital_type"), ())
        )
        return ResearchTimeline(research_id=research_id, measurements=[
            ResearchMeasurement(name=name, value=value, unit=allowed[name],
                                day_from_first_measurement=(timestamp - measurements[0][0]).days)
            for timestamp, name, value in measurements
        ])


def create_account(username: str, role: Literal[
    "administrator", "clinician_reviewer", "researcher", "patient", "doctor"
], password: str) -> None:
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", username) or not 12 <= len(password) <= 256:
        raise ValueError("Use a valid account name and a password of 12 to 256 characters.")
    salt = token_hex(32)
    with engine.begin() as connection:
        connection.execute(text("""
            INSERT INTO medtwin_users (username, role, password_salt, password_digest)
            VALUES (:username, :role, :salt, :digest)
        """), {"username": username, "role": role, "salt": salt, "digest": password_digest(password, salt)})
