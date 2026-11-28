"""Run in a migrated synthetic PostgreSQL database with MEDTWIN_AUTH=1."""

from secrets import token_hex, token_urlsafe

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import workspace
from app.database import engine
from app.main import app

pytestmark = pytest.mark.skipif(not workspace.AUTH_ENABLED, reason="Requires the authenticated PostgreSQL workspace")


def test_synthetic_workspace_roles_consent_and_audit():
    password = token_urlsafe(24)
    suffix = token_hex(5)
    usernames = {
        role: f"test-{role.replace('_', '-')}-{suffix}" for role in workspace.ROLES
    }
    for role in workspace.ROLES:
        workspace.create_account(usernames[role], role, password)

    unauthorized = TestClient(app, base_url="https://testserver")
    assert unauthorized.get("/patients").status_code == 401
    assert unauthorized.post("/auth/login", headers={"Origin": "https://unapproved.test"}, json={
        "username": usernames["administrator"], "password": password,
    }).status_code == 403

    def login(role):
        client = TestClient(app, base_url="https://testserver")
        result = client.post("/auth/login", json={"username": usernames[role], "password": password})
        assert result.status_code == 200, result.text
        assert "HttpOnly" in result.headers["set-cookie"]
        return client

    admin = login("administrator")
    clinician = login("clinician_reviewer")
    researcher = login("researcher")

    assigned, other = f"assigned-{suffix}", f"other-{suffix}"
    result = admin.post("/ehr/import", json={"records": [
        {"patient_id": assigned, "display_name": "Assigned sample", "current_medications": ["metformin"]},
        {"patient_id": other, "display_name": "Separate sample"},
    ]})
    assert result.status_code == 200, result.text
    for role in ("clinician_reviewer", "researcher"):
        result = admin.put(f"/auth/patients/{assigned}/assignments", json={"username": usernames[role], "allowed": True})
        assert result.status_code == 200, result.text

    assert [patient["patient_id"] for patient in clinician.get("/patients").json()] == [assigned]
    assert clinician.get(f"/digital-twin/{assigned}").status_code == 200
    assert clinician.get(f"/digital-twin/{other}").status_code == 403
    assert clinician.post("/ehr/import", json={"records": [{"patient_id": other}]}).status_code == 403
    assert researcher.get("/patients").json() == []
    assert researcher.get(f"/patients/{assigned}").status_code == 403
    assert admin.put(f"/auth/patients/{assigned}/research-consent", json={"research_allowed": True}).status_code == 200
    assert [patient["patient_id"] for patient in researcher.get("/patients").json()] == [assigned]
    assert researcher.get(f"/patients/{assigned}").status_code == 200
    assert researcher.get(f"/digital-twin/{assigned}/export").status_code == 403
    assert clinician.get(f"/digital-twin/{assigned}/medication-summary/export").status_code == 200
    assert admin.put(f"/auth/patients/{assigned}/research-consent", json={"research_allowed": False}).status_code == 200
    assert researcher.get(f"/patients/{assigned}").status_code == 403

    example = next(item["example"] for item in clinician.get("/conditions").json() if item["id"] == "heart-disease")
    assert clinician.post("/predict/heart-disease", json={**example, "patient_id": other}).status_code == 403
    prediction = clinician.post("/predict/heart-disease", json={**example, "patient_id": assigned})
    assert prediction.status_code == 200, prediction.text
    review_path = f"/predictions/{prediction.json()['prediction_id']}/clinician-review"
    review = clinician.post(review_path, json={"decision": "accepted", "clinician_id": "untrusted-client-label"})
    assert review.status_code == 200, review.text
    assert review.json()["clinician_review"]["clinician_id"] == usernames["clinician_reviewer"]
    assert clinician.post("/auth/logout").status_code == 200
    assert clinician.get(f"/patients/{assigned}").status_code == 401

    with engine.connect() as connection:
        events = set(connection.execute(text("""
            SELECT username, action, patient_id, status FROM medtwin_access_audit
            WHERE patient_id IN (:assigned, :other)
        """), {"assigned": assigned, "other": other}))
    assert (usernames["administrator"], "POST /ehr/import", assigned, 200) in events
    assert (usernames["clinician_reviewer"], "GET /digital-twin/{patient_id}", other, 403) in events
    assert (usernames["clinician_reviewer"], "POST /predictions/{prediction_id}/clinician-review", assigned, 200) in events
    assert (usernames["clinician_reviewer"], "GET /digital-twin/{patient_id}/medication-summary/export", assigned, 200) in events
