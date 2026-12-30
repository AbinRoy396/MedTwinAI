"""Run in a migrated synthetic PostgreSQL database with MEDTWIN_AUTH=1."""

from secrets import token_hex, token_urlsafe
from concurrent.futures import ThreadPoolExecutor
from threading import Event
from uuid import uuid4

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app import database, postgres_store, workspace
from app.database import engine
from app.main import app
from conftest import test_client as make_client

pytestmark = pytest.mark.skipif(not workspace.AUTH_ENABLED, reason="Requires the authenticated PostgreSQL workspace")


def test_synthetic_workspace_roles_consent_and_audit(monkeypatch):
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

    with engine.begin() as connection:
        connection.execute(text("""
            INSERT INTO medtwin_research_consent (patient_id, allowed, recorded_by, purpose)
            VALUES (:patient, TRUE, :actor, 'legacy_unspecified')
        """), {"patient": assigned, "actor": usernames["administrator"]})

    assert [patient["patient_id"] for patient in clinician.get("/patients").json()] == [assigned]
    assert clinician.get(f"/digital-twin/{assigned}").status_code == 200
    encounter = clinician.post(f"/digital-twin/{assigned}/experimental-encounters", json={
        "request_id": str(uuid4()),
    })
    assert encounter.status_code == 200, encounter.text
    representation = (
        f"/digital-twin/{assigned}/experimental-encounters/"
        f"{encounter.json()['encounter_id']}/representation"
    )
    assert clinician.get(representation).status_code == 200
    assert researcher.get(representation).status_code == 403
    assert clinician.get(representation.replace(f"/{assigned}/", f"/{other}/")).status_code == 403
    history = f"/patients/{assigned}/medical-history"
    assert unauthorized.get(history).status_code == 401
    assert clinician.get(f"/patients/{other}/medical-history").status_code == 403
    assert researcher.get(history).status_code == 403
    second_username = f"second-clinician-{suffix}"
    workspace.create_account(second_username, "clinician_reviewer", password)
    assert admin.put(f"/auth/patients/{assigned}/assignments", json={
        "username": second_username, "allowed": True,
    }).status_code == 200
    second_clinician = TestClient(app, base_url="https://testserver")
    assert second_clinician.post("/auth/login", json={"username": second_username, "password": password}).status_code == 200
    for actor, username, day in ((second_clinician, second_username, 2),
                                 (clinician, usernames["clinician_reviewer"], 1)):
        visit = actor.post(history + "/consultations", json={
            "event_id": str(uuid4()), "occurred_at": f"2020-01-0{day}T00:00:00Z",
            "title": "Synthetic consultation", "diagnoses": ["synthetic diagnosis"],
        })
        assert visit.status_code == 200, visit.text
        assert visit.json()["author"] == username
        assert visit.json()["verification_status"] == "clinician_recorded"
    assert [row["author"] for row in clinician.get(history).json() if row["event_type"] == "consultation"] == [
        usernames["clinician_reviewer"], second_username,
    ]
    medication = {
        "drug_name": "metformin", "dose": "", "route": "", "frequency": "",
        "event_type": "medication_start", "prescriber": "untrusted-label",
    }
    written = second_clinician.post(f"/digital-twin/{assigned}/medications", json=medication)
    assert written.status_code == 200, written.text
    assert written.json()["prescriber"] == second_username
    assert second_clinician.post(f"/digital-twin/{other}/medications", json=medication).status_code == 403
    assert any(row.get("author") == second_username and row["event_type"] == "medication_start"
               for row in clinician.get(f"/patients/{assigned}/medication-history").json())
    assert clinician.get(f"/digital-twin/{other}").status_code == 403
    assert clinician.post("/ehr/import", json={"records": [{"patient_id": other}]}).status_code == 403
    research_url = "/auth/research/patients"
    consent_url = f"/auth/patients/{assigned}/research-consent"
    purpose = {"purpose": "longitudinal_measurements"}
    assert researcher.get("/patients").status_code == 403
    assert researcher.get(research_url).json() == []
    assert researcher.get(f"/patients/{assigned}").status_code == 403
    assert admin.put(consent_url, json={"research_allowed": True}).status_code == 422
    assert admin.put(consent_url, json={**purpose, "research_allowed": True}).status_code == 200
    assert admin.post(f"/digital-twin/{assigned}/vitals", json={
        "vital_type": "heart_rate", "value": 70, "unit": "/min", "source": "private-source",
    }).status_code == 200
    records = researcher.get(research_url).json()
    assert len(records) == 1 and set(records[0]) == {"research_id"}
    research_id = records[0]["research_id"]
    assert research_id != assigned
    details = researcher.get(f"{research_url}/{research_id}").json()
    assert set(details) == {"research_id", "purpose", "measurements"}
    assert details["measurements"] == [{
        "name": "heart_rate", "value": 70.0, "unit": "bpm", "day_from_first_measurement": 0,
    }]
    assert researcher.get(f"/digital-twin/{assigned}").status_code == 403
    assert researcher.get(history).status_code == 403
    assert clinician.get(f"/digital-twin/{assigned}/medication-summary/export").status_code == 200

    initially_allowed = Event()
    membership = workspace._research_membership

    def signal_membership(*args):
        result = membership(*args)
        if result:
            initially_allowed.set()
        return result

    with monkeypatch.context() as patch, ThreadPoolExecutor(max_workers=1) as workers:
        patch.setattr(workspace, "_research_membership", signal_membership)
        with postgres_store.workspace_transaction(write=True, patient_id=assigned) as connection:
            future = workers.submit(researcher.get, f"{research_url}/{research_id}")
            assert initially_allowed.wait(5)
            connection.execute(text("""
                UPDATE medtwin_research_consent SET allowed = FALSE
                WHERE patient_id = :patient_id AND purpose = 'longitudinal_measurements'
            """), {"patient_id": assigned})
        assert future.result(timeout=5).status_code == 403
    assert admin.put(consent_url, json={**purpose, "research_allowed": False}).status_code == 200
    assert researcher.get(research_url).json() == []

    assignment_checked = Event()
    assigned_patients = workspace.assigned_patients

    def signal_assignment(user):
        allowed = assigned_patients(user)
        assignment_checked.set()
        return allowed

    with monkeypatch.context() as patch, ThreadPoolExecutor(max_workers=1) as workers:
        patch.setattr(workspace, "assigned_patients", signal_assignment)
        with postgres_store.workspace_transaction(write=True, patient_id=assigned) as connection:
            pending = workers.submit(clinician.get, f"/digital-twin/{assigned}")
            assert assignment_checked.wait(5)
            connection.execute(text("""
                DELETE FROM medtwin_assignments WHERE username = :username AND patient_id = :patient
            """), {"username": usernames["clinician_reviewer"], "patient": assigned})
        assert pending.result(timeout=5).status_code == 403
    assert clinician.get(representation).status_code == 403
    assert admin.put(f"/auth/patients/{assigned}/assignments", json={
        "username": usernames["clinician_reviewer"], "allowed": True,
    }).status_code == 200
    assert clinician.get(representation).status_code == 200

    example = next(item["example"] for item in clinician.get("/conditions").json() if item["id"] == "heart-disease")
    assert clinician.post("/predict/heart-disease", json={**example, "patient_id": other}).status_code == 403
    prediction = clinician.post("/predict/heart-disease", json={**example, "patient_id": assigned})
    assert prediction.status_code == 200, prediction.text
    explain_path=f"/predictions/{prediction.json()['prediction_id']}/explanation"
    response=clinician.post(explain_path,json={})
    assert response.status_code==200 and "no-store" in response.headers["cache-control"]
    assert unauthorized.post(explain_path,json={}).status_code==401
    assert researcher.post(explain_path,json={}).status_code==403
    other_prediction=admin.post("/predict/heart-disease",json={**example,"patient_id":other}).json()
    assert clinician.post(f"/predictions/{other_prediction['prediction_id']}/explanation",json={}).status_code==403
    unlinked=admin.post("/predict/heart-disease",json=example)
    assert unlinked.status_code==200
    assert admin.post(f"/predictions/{unlinked.json()['prediction_id']}/explanation",json={}).status_code==403
    assignment=f"/auth/patients/{assigned}/assignments"
    assert admin.put(assignment,json={"username":usernames["clinician_reviewer"],"allowed":False}).status_code==200
    assert clinician.post(explain_path,json={}).status_code==403
    assert admin.put(assignment,json={"username":usernames["clinician_reviewer"],"allowed":True}).status_code==200
    review_path = f"/predictions/{prediction.json()['prediction_id']}/clinician-review"
    headers = {"Idempotency-Key": str(uuid4())}
    original_insert = workspace._insert_audit

    def fail_review_audit(connection, username, action, patient_ids, status):
        if action.endswith("/clinician-review"):
            raise RuntimeError("Synthetic audit failure")
        original_insert(connection, username, action, patient_ids, status)

    with monkeypatch.context() as patch:
        patch.setattr(workspace, "_insert_audit", fail_review_audit)
        with pytest.raises(Exception, match="Synthetic audit failure"):
            clinician.post(review_path, json={"decision": "accepted"}, headers=headers)
    assert clinician.get(f"/patients/{assigned}").json()["predictions"][0]["clinician_review"]["status"] == "pending"

    review = clinician.post(review_path, json={"decision": "accepted", "clinician_id": "untrusted-client-label"}, headers=headers)
    assert review.status_code == 200, review.text
    assert review.json()["clinician_review"]["clinician_id"] == usernames["clinician_reviewer"]
    assert clinician.post(review_path, json={"decision": "overridden", "note": "Second revision"}).status_code == 200
    assert clinician.post(review_path, json={"decision": "accepted"}, headers=headers).json() == review.json()
    assert clinician.post(review_path, json={"decision": "overridden"}, headers=headers).status_code == 409
    vital_path = f"/digital-twin/{assigned}/vitals"
    vital_headers = {"Idempotency-Key": str(uuid4())}
    payload = {"vital_type": "heart_rate", "value": 72, "unit": "bpm"}
    with ThreadPoolExecutor(max_workers=2) as workers:
        requests = [workers.submit(admin.post, vital_path, json=payload, headers=vital_headers) for _ in range(2)]
        responses = [pending.result(timeout=10) for pending in requests]
    assert [response.status_code for response in responses] == [200, 200]
    assert responses[0].json() == responses[1].json()
    assert len([v for v in admin.get(f"/digital-twin/{assigned}/export").json()["vital_signs"] if v["value"] == 72]) == 1
    assert clinician.post("/auth/logout").status_code == 200
    assert clinician.get(f"/patients/{assigned}").status_code == 401
    assert clinician.get(representation).status_code == 401
    with engine.begin() as connection:
        connection.execute(text("UPDATE medtwin_sessions SET expires_at = now() WHERE username = :user"),
                           {"user": usernames["researcher"]})
    assert researcher.get(research_url).status_code == 401

    with engine.connect() as connection:
        revisions = connection.execute(text("""
            SELECT actor, decision, note, reviewed_at FROM medtwin_review_revisions
            WHERE prediction_id = :prediction_id ORDER BY revision_id
        """), {"prediction_id": prediction.json()["prediction_id"]}).all()
        events = set(connection.execute(text("""
            SELECT username, action, patient_id, status FROM medtwin_access_audit
            WHERE patient_id IN (:assigned, :other)
        """), {"assigned": assigned, "other": other}))
    assert (usernames["administrator"], "POST /ehr/import", assigned, 200) in events
    assert (usernames["clinician_reviewer"], "GET /digital-twin/{patient_id}", other, 403) in events
    assert (usernames["clinician_reviewer"], "POST /predictions/{prediction_id}/clinician-review", assigned, 200) in events
    assert (usernames["clinician_reviewer"], "POST /predictions/{prediction_id}/explanation", assigned, 200) in events
    assert (usernames["clinician_reviewer"], "GET /digital-twin/{patient_id}/medication-summary/export", assigned, 200) in events
    assert [tuple(row[:3]) for row in revisions] == [
        (usernames["clinician_reviewer"], "accepted", None),
        (usernames["clinician_reviewer"], "overridden", "Second revision"),
    ]
    assert all(row.reviewed_at is not None for row in revisions)
    with pytest.raises(DBAPIError, match="append-only"):
        with engine.begin() as connection:
            connection.execute(text("""
                DELETE FROM medtwin_review_revisions WHERE prediction_id = :prediction_id
            """), {"prediction_id": prediction.json()["prediction_id"]})


def test_login_source_limits_and_account_backoff_are_independent():
    suffix = token_hex(5)
    username = f"rate-{suffix}"
    password = token_urlsafe(24)
    workspace.create_account(username, "researcher", password)
    source = f"2001:db8:{suffix[:4]}:{suffix[4:8]}::{suffix[8:]}"
    for index in range(20):
        workspace.admit_login(source, f"attempt-{suffix}-{index}")
    with pytest.raises(HTTPException) as blocked:
        workspace.admit_login(source, username)
    assert blocked.value.status_code == 429
    exhausted = make_client(app, source=source, base_url="https://localhost")
    credentials = {"username": username, "password": password}
    assert exhausted.post("/auth/login", json=credentials, headers={"X-Forwarded-For": "192.0.2.13"}).status_code == 429

    first = make_client(app, source="192.0.2.11", base_url="https://localhost")
    second = make_client(app, source="192.0.2.12", base_url="https://localhost")
    assert first.post("/auth/login", json={"username": username, "password": "invalid"}).status_code == 401
    assert second.post("/auth/login", json=credentials, headers={"X-Forwarded-For": "192.0.2.13"}).status_code == 429
    with engine.begin() as connection:
        connection.execute(text("""
            UPDATE medtwin_login_accounts SET next_attempt = now() WHERE username = :username
        """), {"username": username})
    assert second.post("/auth/login", json=credentials).status_code == 200


def test_concurrent_postgres_writers_preserve_independent_timeline_changes(
    postgres_schema, monkeypatch,
):
    postgres_store.migrate(postgres_schema)
    monkeypatch.setattr(database, "engine", postgres_schema)
    monkeypatch.setattr(postgres_store, "engine", postgres_schema)
    monkeypatch.setattr(workspace, "engine", postgres_schema)
    patient_id = f"concurrent-{token_hex(5)}"
    profile = {"patient_id": patient_id, "display_name": "Synthetic concurrency fixture"}
    postgres_store.save_patients([(profile, {"observations": []})])

    def append_observation(observation):
        with postgres_store.workspace_transaction(write=True, patient_id=patient_id):
            twin = postgres_store.read_twin(patient_id)
            twin["observations"].append(observation)
            postgres_store.save_patients([(profile, twin)])

    with ThreadPoolExecutor(max_workers=4) as workers:
        list(workers.map(append_observation, range(12)))
    assert sorted(postgres_store.read_twin(patient_id)["observations"]) == list(range(12))
