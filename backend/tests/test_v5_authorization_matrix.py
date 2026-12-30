"""Synthetic authorization matrix; no database or clinical record access."""

import asyncio

import pytest
from fastapi import HTTPException, Request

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
