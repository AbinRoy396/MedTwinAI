"""Synthetic authorization matrix; no database or clinical record access."""

import asyncio
import re
from types import SimpleNamespace

import pytest
from fastapi import HTTPException, Request
from fastapi.testclient import TestClient

from app import patient_access, workspace
from app.main import app


ENCOUNTER = "/digital-twin/{patient_id}/experimental-encounters/{encounter_id}"
CASES = [
    ("GET", ENCOUNTER + "/revisions", "records:read"),
    ("GET", ENCOUNTER + "/evidence", "records:read"),
    ("GET", ENCOUNTER + "/representation", "records:read"),
    ("POST", ENCOUNTER + "/snapshot", "records:read"),
    ("POST", ENCOUNTER + "/revisions", "clinical_records:amend"),
    ("GET", "/digital-twin/{patient_id}/export", "records:read"),
    # Saved-prediction operations intentionally have no doctor grant scope.
    ("POST", "/predictions/{prediction_id}/explanation", None),
]


@pytest.mark.parametrize("method,path,needed", CASES)
def test_patient_research_role_and_scope_matrix(monkeypatch, method, path, needed):
    route = next(route for route in app.routes if route.path == path and method in route.methods)
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    monkeypatch.setattr(workspace, "prediction_patient", lambda _: "synthetic-owned")

    def check(role, scopes=(), patient="synthetic-owned", signed_in=True,
              assigned=True, patient_owned=False):
        monkeypatch.setattr(patient_access, "is_patient_owned", lambda _: patient_owned)
        monkeypatch.setattr(workspace, "assigned_patients", lambda _: (
            {"synthetic-owned"} if assigned else set()))
        monkeypatch.setattr(workspace, "principal", lambda _: (
            {"username": "synthetic-" + role, "role": role} if signed_in else None))
        monkeypatch.setattr(patient_access, "access_allowed", lambda user, actor_role, target, scope:
            (target == "synthetic-owned" and scope in scopes, None))
        params = {"patient_id": patient, "encounter_id": "00000000-0000-4000-8000-000000000001"}
        if "{prediction_id}" in path:
            params = {"prediction_id": "synthetic-prediction"}
        scope = {"type": "http", "method": method, "scheme": "https",
                 "path": path.replace("{patient_id}", patient),
                 "server": ("testserver", 443), "client": ("127.0.0.1", 1000),
                 "headers": [], "route": route, "path_params": params}
        try:
            asyncio.run(workspace.authorize(Request(scope)))
            return 200
        except HTTPException as error:
            return error.status_code

    assert patient_access.grant_scope_for_request(method, path) == needed
    assert check("administrator") == (403 if path.startswith("/digital-twin/{patient_id}/experimental-") else 200)
    assert check("administrator", patient_owned=True) == 403
    assert check("clinician_reviewer") == 200
    assert check("clinician_reviewer", assigned=False) == 403
    assert check("doctor", (needed,)) == (403 if needed is None else 200)
    assert check("doctor", ()) == 403
    assert check("patient", ("records:read", "clinical_records:amend")) == 403
    assert check("researcher", (needed,)) == 403
    assert check("clinician_reviewer", signed_in=False) == 401


@pytest.mark.parametrize("method,path", sorted(
    (method, path) for method, path in workspace.CLINICIAN_ROUTES
    if "{patient_id}" in path
))
def test_every_patient_scoped_clinician_route_has_effective_grant(monkeypatch, method, path):
    """Exercise the mounted allowlist against the separate doctor-grant policy."""
    route = next(route for route in app.routes if route.path == path and method in route.methods)
    needed = patient_access.grant_scope_for_request(method, path)
    assert needed in {"records:read", "clinical_records:amend", "clinical_notes:write",
                      "medications:manage"}, (method, path)
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    monkeypatch.setattr(workspace, "assigned_patients", lambda _: {"synthetic-owned"})
    monkeypatch.setattr(patient_access, "access_allowed", lambda user, role, patient, scope:
                        (patient == "synthetic-owned" and scope == needed, None))
    params = {"patient_id": "synthetic-owned", "encounter_id": "00000000-0000-4000-8000-000000000001",
              "analysis_id": "00000000-0000-4000-8000-000000000002",
              "simulation_id": "00000000-0000-4000-8000-000000000003"}
    scope = {"type": "http", "method": method, "scheme": "https",
             "path": path.replace("{patient_id}", "synthetic-owned"),
             "server": ("testserver", 443), "client": ("127.0.0.1", 1000),
             "headers": [], "route": route, "path_params": params}
    for role in ("clinician_reviewer", "doctor"):
        monkeypatch.setattr(workspace, "principal", lambda _, role=role: {
            "username": "synthetic-" + role, "role": role})
        asyncio.run(workspace.authorize(Request(scope)))
    monkeypatch.setattr(patient_access, "access_allowed", lambda *_: (False, None))
    with pytest.raises(HTTPException) as denied:
        asyncio.run(workspace.authorize(Request(scope)))
    assert denied.value.status_code == 403


def test_every_mounted_api_route_has_explicit_signed_out_boundary(monkeypatch):
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    public = {"/health", "/auth/login", "/auth/session",
              "/auth/register/patient", "/auth/register/doctor"}
    framework = {"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}
    checked = set()
    for route in app.routes:
        if route.path in framework:
            continue
        for method in route.methods - {"HEAD", "OPTIONS"}:
            scope = {"type": "http", "method": method, "scheme": "https",
                     "path": route.path, "server": ("testserver", 443),
                     "client": ("127.0.0.1", 1000), "headers": [],
                     "route": route, "path_params": {}}
            try:
                asyncio.run(workspace.authorize(Request(scope)))
                status = 200
            except HTTPException as error:
                status = error.status_code
            assert status == (200 if route.path in public else 401), (method, route.path)
            checked.add((method, route.path))
    assert len(checked) >= 100


def test_every_mounted_private_route_rejects_actual_signed_out_request(monkeypatch):
    """Exercise the real ASGI stack; no workspace database is opened."""
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    monkeypatch.setattr(workspace, "audit", lambda *_: None)
    public = {"/health", "/auth/login", "/auth/session",
              "/auth/register/patient", "/auth/register/doctor"}
    framework = {"/openapi.json", "/docs", "/docs/oauth2-redirect", "/redoc"}
    checked = set()
    with TestClient(app, base_url="https://testserver") as client:
        for route in app.routes:
            if route.path in public | framework:
                continue
            concrete = re.sub(r"\{[^}]+\}", "00000000-0000-4000-8000-000000000001", route.path)
            for method in route.methods - {"HEAD", "OPTIONS"}:
                response = client.request(method, concrete, content=b"")
                # FastAPI may reject an empty body before resolving auth dependencies.
                assert (response.status_code == 401 or
                        response.status_code == 422 and method not in {"GET", "HEAD"}), (
                            method, route.path, response.status_code)
                checked.add((method, route.path))
    assert len(checked) >= 100


@pytest.mark.parametrize("method,path", sorted(workspace.DOCUMENT_ROUTES))
def test_document_route_role_matrix(monkeypatch, method, path):
    # Document endpoints are mounted only with the optional document workspace.
    # Audit the policy even when that surface is disabled in the ordinary demo.
    route = next((route for route in app.routes if route.path == path and method in route.methods),
                 SimpleNamespace(path=path))
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    monkeypatch.setattr(workspace, "assigned_patients", lambda _: {"synthetic-owned"})
    monkeypatch.setattr(patient_access, "access_allowed", lambda user, role, patient, scope:
                        (patient == "synthetic-owned", None))
    params = {"patient_id": "synthetic-owned"}
    scope = {"type": "http", "method": method, "scheme": "https",
             "path": path.replace("{patient_id}", "synthetic-owned"),
             "server": ("testserver", 443), "client": ("127.0.0.1", 1000),
             "headers": [], "route": route, "path_params": params}

    def status(role):
        monkeypatch.setattr(workspace, "principal", lambda _: {
            "username": "synthetic-" + role, "role": role})
        try:
            asyncio.run(workspace.authorize(Request(scope)))
            return 200
        except HTTPException as error:
            return error.status_code

    assert status("clinician_reviewer") == 200
    assert status("researcher") == 403
    assert status("administrator") == 403
    assert status("patient") == (200 if patient_access.patient_document_route_allowed(method, path) else 403)
    needed = patient_access.grant_scope_for_request(method, path)
    assert status("doctor") == (200 if needed is not None else 404)
