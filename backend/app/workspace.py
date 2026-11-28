"""Optional access controls for the synthetic PostgreSQL workspace."""

import os
import re
from hashlib import scrypt, sha256
from hmac import compare_digest
from secrets import token_hex, token_urlsafe
from typing import Literal

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import text
from starlette.concurrency import run_in_threadpool

from app.config import get_settings
from app.database import engine

AUTH_ENABLED = os.getenv("MEDTWIN_AUTH", "0") == "1"
if AUTH_ENABLED and os.getenv("MEDTWIN_STORAGE") != "postgres":
    raise RuntimeError("Workspace sign-in requires PostgreSQL.")
if AUTH_ENABLED and "*" in get_settings().cors_origins:
    raise RuntimeError("Workspace sign-in requires explicit allowed origins.")
COOKIE = "medtwin_session"
COOKIE_SECURE = os.getenv("MEDTWIN_AUTH_COOKIE_SECURE", "1") == "1"
ROLES = ("administrator", "clinician_reviewer", "researcher")
router = APIRouter(prefix="/auth", tags=["workspace access"])

PATIENT_READS = {
    "/digital-twin/{patient_id}/activity",
    "/patients/{patient_id}", "/digital-twin/{patient_id}",
    "/digital-twin/{patient_id}/summary", "/digital-twin/{patient_id}/risk-trajectory/{condition}",
}
CLINICIAN_ROUTES = {
    ("GET", "/digital-twin/{patient_id}/medication-summary/export"),
    ("GET", "/digital-twin/{patient_id}/export"),
    ("POST", "/digital-twin/{patient_id}/medications/assess"),
    ("GET", "/digital-twin/{patient_id}/medications/checks"),
    ("GET", "/digital-twin/{patient_id}/medications/context"),
    ("POST", "/digital-twin/{patient_id}/medications/checks"),
    ("POST", "/predict/heart-disease"),
    ("POST", "/predict/diabetes"),
    ("POST", "/predict/chronic-kidney-disease"),
    ("POST", "/predict/liver-disease"),
    ("POST", "/predict/pneumonia"),
    ("POST", "/predictions/{prediction_id}/clinician-review"),
}


def password_digest(password: str, salt: str) -> str:
    return scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**15, r=8, p=1, maxmem=64 * 1024**2).hex()


def session_digest(token: str) -> str:
    return sha256(token.encode()).hexdigest()


def audit(username: str | None, action: str, patient_ids: list[str | None], status: int) -> None:
    with engine.begin() as connection:
        connection.execute(text("""
            INSERT INTO medtwin_access_audit (username, action, patient_id, status)
            VALUES (:username, :action, :patient_id, :status)
        """), [
            {"username": username, "action": action, "patient_id": patient_id, "status": status}
            for patient_id in patient_ids
        ])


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
    with engine.connect() as connection:
        return set(connection.execute(text("""
            SELECT a.patient_id FROM medtwin_assignments a
            LEFT JOIN medtwin_research_consent c ON c.patient_id = a.patient_id
            WHERE a.username = :username AND (:role <> 'researcher' OR c.allowed IS TRUE)
        """), user).scalars())


def prediction_patient(prediction_id: str) -> str | None:
    with engine.connect() as connection:
        return connection.execute(text("""
            SELECT patient_id FROM medtwin_predictions WHERE prediction_id = :id
        """), {"id": prediction_id}).scalar_one_or_none()


async def authorize(request: Request) -> None:
    if not AUTH_ENABLED:
        return
    path = request.scope["route"].path
    method = request.method
    if method not in {"GET", "HEAD", "OPTIONS"}:
        origin = request.headers.get("origin")
        if origin is not None and origin != str(request.base_url).rstrip("/") and origin not in get_settings().cors_origins:
            raise HTTPException(403, "Request origin is not allowed.")
    if path in {"/health", "/auth/login", "/auth/session"}:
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
    if role == "administrator" or (method == "GET" and path in {"/conditions", "/patients"}):
        return
    if path == "/auth/logout" and method == "POST":
        return
    permitted = (method == "GET" and path in PATIENT_READS) or (
        role == "clinician_reviewer" and (method, path) in CLINICIAN_ROUTES
    )
    if not permitted or patient_id is None or patient_id not in await run_in_threadpool(assigned_patients, user):
        raise HTTPException(403, "You do not have access to this workspace action.")


async def audit_request(request: Request, call_next):
    response = await call_next(request)
    action = getattr(request.state, "audit_action", None)
    if action:
        user = getattr(request.state, "user", None)
        patient_ids = getattr(request.state, "audit_patient_ids", None) or [request.state.patient_id]
        await run_in_threadpool(audit, user["username"] if user else None, action, patient_ids, response.status_code)
        response.headers["Cache-Control"] = "no-store"
    return response


class LoginInput(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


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
    with engine.begin() as connection:
        connection.execute(text("SELECT pg_advisory_xact_lock(49172022)"))
        failures = connection.execute(text("""
            SELECT count(*), count(*) FILTER (WHERE username = :username) FROM medtwin_access_audit
            WHERE action = 'sign_in' AND status = 401
            AND occurred_at > now() - interval '5 minutes'
        """), {"username": username}).one()
        if failures[0] >= 100 or failures[1] >= 10:
            raise HTTPException(429, "Too many sign-in attempts. Try again in a few minutes.")
        user = connection.execute(text("""
            SELECT role, password_salt, password_digest FROM medtwin_users WHERE username = :username
        """), {"username": username}).mappings().one_or_none()
        digest = password_digest(payload.password, user["password_salt"] if user else "0" * 64)
        valid = compare_digest(digest, user["password_digest"] if user else "0" * 128) and user is not None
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
def set_assignment(patient_id: str, payload: AssignmentInput):
    if not AUTH_ENABLED:
        raise HTTPException(404, "Workspace sign-in is disabled.")
    with engine.begin() as connection:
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
    return {"allowed": payload.allowed}


class ConsentInput(BaseModel):
    research_allowed: bool


@router.put("/patients/{patient_id}/research-consent")
def set_consent(patient_id: str, payload: ConsentInput, request: Request):
    if not AUTH_ENABLED:
        raise HTTPException(404, "Workspace sign-in is disabled.")
    with engine.begin() as connection:
        result = connection.execute(text("""
            INSERT INTO medtwin_research_consent (patient_id, allowed, recorded_by)
            SELECT patient_id, :allowed, :username FROM medtwin_patients WHERE patient_id = :patient_id
            ON CONFLICT (patient_id) DO UPDATE SET
                allowed = excluded.allowed, recorded_by = excluded.recorded_by, recorded_at = now()
            RETURNING patient_id
        """), {"patient_id": patient_id, "allowed": payload.research_allowed, "username": request.state.user["username"]})
        if result.scalar_one_or_none() is None:
            raise HTTPException(404, "Patient was not found.")
    return {"research_allowed": payload.research_allowed}


def create_account(username: str, role: Literal["administrator", "clinician_reviewer", "researcher"], password: str) -> None:
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}", username) or not 12 <= len(password) <= 256:
        raise ValueError("Use a valid account name and a password of 12 to 256 characters.")
    salt = token_hex(32)
    with engine.begin() as connection:
        connection.execute(text("""
            INSERT INTO medtwin_users (username, role, password_salt, password_digest)
            VALUES (:username, :role, :salt, :digest)
        """), {"username": username, "role": role, "salt": salt, "digest": password_digest(password, salt)})
