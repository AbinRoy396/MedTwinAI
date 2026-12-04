"""Patient-owned access flows; requires the disposable PostgreSQL 16 fixture."""

from uuid import uuid4

from fastapi import Depends, FastAPI
import pytest
from datetime import datetime, timezone

from app import main, patient_access, postgres_store, state_store, workspace
from app.postgres_store import migrate
from conftest import test_client as local_client


def build_test_app():
    test_app = FastAPI(dependencies=[Depends(workspace.authorize)])
    test_app.include_router(workspace.router)
    test_app.include_router(patient_access.router)
    test_app.add_api_route("/patients/{patient_id}", main.get_patient_timeline, methods=["GET"])
    test_app.add_api_route(
        "/patients/{patient_id}/medical-history/entries",
        main.create_manual_entry,
        methods=["POST"],
    )
    test_app.add_api_route(
        "/patients/{patient_id}/medical-history/entries",
        main.list_manual_entries,
        methods=["GET"],
    )
    test_app.add_api_route(
        "/patients/{patient_id}/medical-history/patient-reports",
        main.submit_patient_report,
        methods=["POST"],
    )
    test_app.add_api_route(
        "/patients/{patient_id}/medical-history",
        main.get_medical_history,
        methods=["GET"],
    )
    test_app.add_api_route(
        "/digital-twin/{patient_id}/medications",
        main.add_medication_event,
        methods=["POST"],
    )
    test_app.add_api_route(
        "/digital-twin/{patient_id}/medications/context",
        main.get_medication_check_context,
        methods=["GET"],
    )
    test_app.middleware("http")(workspace.audit_request)
    return test_app


@pytest.fixture
def phase20_client(postgres_schema, monkeypatch):
    migrate(postgres_schema)
    monkeypatch.setattr(workspace, "engine", postgres_schema)
    monkeypatch.setattr(postgres_store, "engine", postgres_schema)
    monkeypatch.setattr(workspace, "AUTH_ENABLED", True)
    monkeypatch.setattr(workspace, "COOKIE_SECURE", True)
    monkeypatch.setattr(state_store, "_storage", "postgres")
    monkeypatch.setattr(state_store, "postgres_store", postgres_store, raising=False)
    test_app = build_test_app()
    password = "phase20-admin-password"
    workspace.create_account("phase20-admin", "administrator", password)
    admin = local_client(test_app, base_url="https://testserver")
    assert admin.post("/auth/login", json={"username": "phase20-admin", "password": password}).status_code == 200
    with postgres_schema.begin() as connection:
        connection.exec_driver_sql(
            "INSERT INTO medtwin_patients (patient_id, profile) VALUES ('legacy-unclaimed', '{}')"
        )
    return admin, postgres_schema


def register(client, endpoint, username, *, jurisdiction=None):
    body = {"username": username, "password": "phase20-user-password", "display_name": username.title()}
    if jurisdiction:
        body["jurisdiction"] = jurisdiction
    response = client.post(endpoint, json=body)
    assert response.status_code == 201, response.text
    return response.json()


def test_patient_owned_grant_revoke_notifications_and_isolation(phase20_client):
    admin, database = phase20_client
    patient = local_client(build_test_app(), base_url="https://testserver")
    second_patient = local_client(build_test_app(), base_url="https://testserver")
    doctor = local_client(build_test_app(), base_url="https://testserver")
    other_doctor = local_client(build_test_app(), base_url="https://testserver")

    register(patient, "/auth/register/patient", "patient-one")
    profile = patient.get("/v2/me/profile").json()
    updated_profile = patient.patch("/v2/me/profile", json={"display_name": "Patient One Updated"})
    assert updated_profile.status_code == 200
    assert updated_profile.json()["profile"]["display_name"] == "Patient One Updated"
    register(second_patient, "/auth/register/patient", "patient-two")
    second_profile = second_patient.get("/v2/me/profile").json()
    register(doctor, "/auth/register/doctor", "doctor-one", jurisdiction="Synthetic Region")
    register(other_doctor, "/auth/register/doctor", "doctor-two", jurisdiction="Synthetic Region")

    assert doctor.get("/v2/doctors/me/status").json()["status"] == "pending"
    patient_id = profile["patient_id"]
    assert admin.get(f"/patients/{patient_id}").status_code == 403
    assert admin.put(f"/auth/patients/{patient_id}/assignments", json={
        "username": "doctor-one", "allowed": True,
    }).status_code == 403
    request_payload = {
        "patient_public_id": str(profile["public_id"]),
        "scopes": ["records:read", "clinical_notes:write", "medications:manage"],
    }
    assert doctor.post("/v2/doctors/access-requests", json=request_payload).status_code == 403
    assert doctor.get(f"/patients/{profile['patient_id']}").status_code == 403

    assert admin.put("/v2/admin/doctors/doctor-one/verification", json={
        "status": "verified", "verification_reference": "synthetic-verification-1",
    }).status_code == 200
    assert admin.put("/v2/admin/doctors/doctor-two/verification", json={
        "status": "verified", "verification_reference": "synthetic-verification-2",
    }).status_code == 200
    assert other_doctor.get(f"/patients/{profile['patient_id']}").status_code == 403
    sharing = patient.post("/v2/me/sharing-challenges")
    assert sharing.status_code == 200
    assert sharing.json()["expires_in_seconds"] == 300
    challenge = sharing.json()["challenge"]
    request_result = doctor.post("/v2/doctors/access-requests", json={
        "sharing_challenge": challenge, "scopes": request_payload["scopes"],
    })
    assert request_result.status_code == 201, request_result.text
    assert other_doctor.post("/v2/doctors/access-requests", json={
        "sharing_challenge": challenge, "scopes": request_payload["scopes"],
    }).status_code == 404
    doctor_requests = doctor.get("/v2/doctors/access-requests").json()
    assert doctor_requests[0]["patient_public_id"] == str(profile["public_id"])
    assert "patient_id" not in doctor_requests[0]
    request_id = request_result.json()["request_id"]
    requests = patient.get("/v2/me/access-requests").json()
    assert len(requests) == 1 and requests[0]["request_id"] == request_id

    assert doctor.get(f"/patients/{patient_id}").status_code == 403
    decision = patient.post(f"/v2/me/access-requests/{request_id}/decision", json={
        "approved": True, "scopes": ["records:read"],
    })
    assert decision.status_code == 200, decision.text
    grant_id = decision.json()["grant_id"]

    view = doctor.get(f"/patients/{patient_id}")
    assert view.status_code == 200, view.text
    assert view.json()["patient"]["patient_id"] == patient_id
    assert doctor.get(f"/digital-twin/{patient_id}/medications/context").status_code == 200
    clinical_write = doctor.post(f"/patients/{patient_id}/medical-history/entries", json={
        "event_id": str(uuid4()), "occurred_at": datetime.now(timezone.utc).isoformat(),
        "title": "Synthetic note", "details": {"kind": "note", "text": "synthetic"},
    })
    assert clinical_write.status_code == 403
    assert doctor.post(f"/digital-twin/{patient_id}/medications", json={
        "drug_name": "Synthetic medication", "dose": "documented dose",
        "event_type": "medication_start",
    }).status_code == 403
    assert doctor.get(f"/patients/{second_profile['patient_id']}").status_code == 403
    assert second_patient.post(f"/v2/me/access-requests/{request_id}/decision", json={
        "approved": False,
    }).status_code == 404
    assert patient.get(f"/patients/legacy-unclaimed").status_code == 403

    notifications = patient.get("/v2/me/notifications").json()
    assert notifications["mode"] == "every_access"
    assert notifications["items"] and notifications["items"][0]["doctor_name"] == "Doctor-One"
    assert "patient_id" not in notifications["items"][0]
    assert patient.get("/v2/me/access-events").json()

    revoked = patient.post(f"/v2/me/grants/{grant_id}/revoke")
    assert revoked.status_code == 200
    assert doctor.get(f"/patients/{patient_id}").status_code == 403
    assert doctor.post(f"/patients/{patient_id}/medical-history/entries", json={
        "event_id": str(uuid4()), "occurred_at": datetime.now(timezone.utc).isoformat(),
        "title": "Synthetic note", "details": {"kind": "note", "text": "synthetic"},
    }).status_code == 403
    with database.connect() as connection:
        status = connection.exec_driver_sql(
            "SELECT status FROM medtwin_access_grants WHERE grant_id = %s",
            (grant_id,),
        ).scalar_one()
    assert status == "revoked"

    next_request = doctor.post("/v2/doctors/access-requests", json=request_payload)
    assert next_request.status_code == 201
    next_request_id = next_request.json()["request_id"]
    approval = patient.post(f"/v2/me/access-requests/{next_request_id}/decision", json={
        "approved": True, "scopes": ["records:read", "clinical_notes:write"],
    })
    assert approval.status_code == 200
    accepted_note = doctor.post(f"/patients/{patient_id}/medical-history/entries", json={
        "event_id": str(uuid4()), "occurred_at": datetime.now(timezone.utc).isoformat(),
        "title": "Synthetic clinician note", "details": {"kind": "note", "text": "synthetic"},
    })
    assert accepted_note.status_code == 200, accepted_note.text
    assert accepted_note.json()["author"] == "doctor-one"
    assert accepted_note.json()["verification_status"] == "clinician_recorded"
    assert patient.post(f"/v2/me/grants/{approval.json()['grant_id']}/revoke").status_code == 200
    assert doctor.get(f"/patients/{patient_id}").status_code == 403
    assert doctor.post(f"/patients/{patient_id}/medical-history/entries", json={
        "event_id": str(uuid4()), "occurred_at": datetime.now(timezone.utc).isoformat(),
        "title": "Synthetic post-revoke note", "details": {"kind": "note", "text": "synthetic"},
    }).status_code == 403


def test_patient_reports_remain_unverified_and_cannot_edit_clinical_entries(phase20_client):
    _, _ = phase20_client
    patient = local_client(build_test_app(), base_url="https://testserver")
    register(patient, "/auth/register/patient", "patient-reporter")
    profile = patient.get("/v2/me/profile").json()
    patient_id = profile["patient_id"]
    event = patient.post(f"/patients/{patient_id}/medical-history/patient-reports", json={
        "event_id": str(uuid4()),
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "title": "Patient supplied synthetic report",
        "observation_name": "Synthetic observation",
        "value": 1.0,
        "unit": "example-unit",
    })
    assert event.status_code == 200, event.text
    assert event.json()["verification_status"] == "patient_reported"
    original_history = patient.get(f"/patients/{patient_id}/medical-history").json()
    assert len(original_history) == 1
    updated = patient.patch("/v2/me/profile", json={"display_name": "Patient Reporter Updated"})
    assert updated.status_code == 200
    assert updated.json()["profile"]["display_name"] == "Patient Reporter Updated"
    updated_history = patient.get(f"/patients/{patient_id}/medical-history").json()
    assert updated_history == original_history
    assert patient.post(f"/patients/{patient_id}/medical-history/entries", json={
        "event_id": str(uuid4()), "occurred_at": datetime.now(timezone.utc).isoformat(),
        "title": "Unverified clinical entry", "details": {"kind": "note", "text": "synthetic"},
    }).status_code == 403
    assert patient.post(f"/digital-twin/{patient_id}/medications", json={
        "drug_name": "Synthetic medication", "dose": "documented dose",
        "event_type": "medication_start",
    }).status_code == 403
