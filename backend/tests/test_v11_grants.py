"""Exercise real doctor grants and session continuity in a disposable workspace."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from secrets import token_hex, token_urlsafe
from threading import Event

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from app import patient_access, workspace
from app.database import engine
from app.main import app
from app.seed_safety import seed


@pytest.mark.skipif(not workspace.AUTH_ENABLED, reason="Authenticated PostgreSQL required")
def test_doctor_grants(monkeypatch):
    with ExitStack() as stack:
        def account(role):
            name = "demo-" + token_hex(5)
            pwd = token_urlsafe(22)
            client = stack.enter_context(TestClient(app, base_url="https://testserver"))
            if role == "doctor":
                assert client.post("/auth/register/doctor", json=dict(username=name, password=pwd,
                    display_name=name, jurisdiction="Synthetic Region")).status_code == 201
            else:
                workspace.create_account(name, role, pwd)
                assert client.post("/auth/login", json=dict(username=name, password=pwd)).status_code == 200
            return name, client

        _, admin = account("administrator")
        reviewer, reviewer_client = account("clinician_reviewer")
        owner, patient = account("patient")
        pid = seed(reviewer, owner)
        other = seed(reviewer, account("patient")[0])
        path = f"/patients/{pid}/safety"
        doctor, client = account("doctor")
        assert client.get("/medications/scope").status_code == 403
        assert admin.put(f"/v2/admin/doctors/{doctor}/verification", json=dict(
            status="verified", verification_reference="synthetic-check")).status_code == 200
        assert client.get("/medications/scope").status_code == 200
        assert client.get(path).status_code == 403

        def approve(scopes):
            challenge = patient.post("/v2/me/sharing-challenges").json()["challenge"]
            rid = client.post("/v2/doctors/access-requests", json=dict(
                sharing_challenge=challenge, scopes=scopes)).json()["request_id"]
            return patient.post(f"/v2/me/access-requests/{rid}/decision", json=dict(
                approved=True, scopes=scopes)).json()["grant_id"]

        grant = approve(["records:read"])
        ecg = f"/digital-twin/{pid}/experimental-ecg"
        demo = dict(format="synthetic", recorded_at="2025-01-01T00:00:00Z",
                    sampling_hz=250, lead="II", unit="mV")
        assert client.post(ecg, json=demo).status_code == 403
        assert client.get(ecg).status_code == 200
        screening = f"/digital-twin/{pid}/experimental-medication-screen"
        assert client.get(screening).status_code == 403
        runs = f"/digital-twin/{pid}/experimental-simulation"
        encounters = f"/digital-twin/{pid}/experimental-encounters"
        stream = {"request_id":"cd71e7ca-eb1f-43ae-a693-f66de7e44d11"}
        assert client.post(encounters, json=stream).status_code == 403
        created = reviewer_client.post(encounters, json=stream)
        assert created.status_code == 200, created.text
        encounter = encounters + "/" + str(created.json()["encounter_id"])
        historical_reads = [encounter + suffix for suffix in
                            ("/revisions", "/evidence", "/representation")]
        historical_reads.append(f"/digital-twin/{pid}/export")
        for route in historical_reads:
            assert client.get(route).status_code == 200, route
            assert client.get(route.replace(f"/{pid}/", f"/{other}/")).status_code == 403
        saved = runs + "/" + client.post(runs, json={"indicator": "egfr"}).json()["simulation_id"]
        assert client.get(saved).status_code == 200
        assert client.get(path).status_code == 200
        assert client.get(f"/patients/{other}/safety").status_code == 403
        assert client.post(path+"/reviews", json={}).status_code == 403
        checked, resume = Event(), Event()
        original = patient_access.access_allowed

        def paused(name, role, target, scope):
            result = original(name, role, target, scope)
            if name == doctor and not checked.is_set():
                checked.set()
                assert resume.wait(15)
            return result

        monkeypatch.setattr(patient_access, "access_allowed", paused)
        with ThreadPoolExecutor(1) as pool:
            read = pool.submit(client.get, path)
            try:
                assert checked.wait(10)
                assert patient.post(f"/v2/me/grants/{grant}/revoke").status_code == 200
            finally:
                resume.set()
            assert read.result().status_code == 403
        for route in historical_reads:
            assert client.get(route).status_code == 403, route
        assert client.get(saved).status_code == 403
        assert client.get(runs).status_code == 403
        assert client.get(ecg).status_code == 403
        assert client.get(path).status_code == 403
        grant = approve(["records:read", "clinical_records:amend", "medications:manage"])
        assert client.post(encounters, json=stream).status_code == 200
        for route in historical_reads:
            assert client.get(route).status_code == 200, route
        ecg_saved = ecg + "/" + client.post(ecg, json=demo).json()["analysis_id"]
        assert client.get(ecg_saved).status_code == 200
        assert client.get(screening).status_code == 200
        assert client.post(screening,json={"additions":[]}).status_code == 200
        alert = client.get(path).json()["alerts"][0]
        assert client.post(path+"/reviews", json=dict(alert_id=alert["alert_id"], revision=0,
            decision="reviewed", reason="Check updated results")).status_code == 200
        with engine.begin() as conn:
            conn.execute(text("""UPDATE medtwin_access_grants SET granted_at=now()-interval '2 days',
                expires_at=now()-interval '1 day' WHERE grant_id=:g"""), dict(g=grant))
        assert client.get(ecg_saved).status_code == 403
        for route in historical_reads:
            assert client.get(route).status_code == 403, route
        assert client.post(encounters, json=stream).status_code == 403
        assert client.get(screening).status_code == 403
        assert client.get(saved).status_code == 403
        assert client.get(path).status_code == 403
