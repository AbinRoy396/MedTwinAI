"""Authenticated Phase 11 tests. Run only against a disposable migrated database."""

from concurrent.futures import ThreadPoolExecutor
from secrets import token_hex, token_urlsafe
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import text

from app import workspace
from app.database import engine
from app.main import app
from conftest import test_client as local_client

pytestmark = pytest.mark.skipif(not workspace.AUTH_ENABLED, reason="Requires authenticated PostgreSQL workspace")


@pytest.fixture
def clinic():
    suffix = token_hex(5)
    password = token_urlsafe(24)
    actors = {}
    source = "127.1." + str(int(suffix[:2], 16)) + "." + str(int(suffix[2:4], 16))
    for label, role in (("admin", "administrator"), ("clinician", "clinician_reviewer"),
                        ("unassigned", "clinician_reviewer"), ("researcher", "researcher")):
        username = f"manual-{label}-{suffix}"
        workspace.create_account(username, role, password)
        client = local_client(app, base_url="https://testserver", source=source)
        assert client.post("/auth/login", json={"username": username, "password": password}).status_code == 200
        actors[label] = client, username
    admin, _ = actors["admin"]
    patient = admin.post("/patients", json={"display_name": f"Synthetic Alpha {suffix}", "age": 40})
    other = admin.post("/patients", json={"display_name": f"Synthetic Beta {suffix}", "age": 41})
    assert patient.status_code == other.status_code == 201
    patient_id, other_id = patient.json()["patient_id"], other.json()["patient_id"]
    for label in ("clinician", "researcher"):
        assert admin.put(f"/auth/patients/{patient_id}/assignments",
                         json={"username": actors[label][1], "allowed": True}).status_code == 200
    return actors, patient_id, other_id, suffix


def entry(details, **changes):
    return {"event_id": str(uuid4()), "occurred_at": "2026-01-02T10:00:00Z",
            "title": "Synthetic observation", "details": details, **changes}


def test_patient_visibility_and_manual_authorization(clinic):
    actors, patient, other, suffix = clinic
    admin, _ = actors["admin"]
    clinician, author = actors["clinician"]
    no_session = TestClient(app, base_url="https://testserver")
    path = f"/patients/{patient}/medical-history/entries"
    payload = entry({"kind": "note", "text": "Synthetic recorded note."})
    assert [x["patient_id"] for x in clinician.get("/patients", params={"q": suffix}).json()] == [patient]
    assert clinician.get("/patients", params={"q": "Beta"}).json() == []
    assert len(admin.get("/patients", params={"q": suffix, "limit": 1}).json()) == 1
    for client, code in ((no_session, 401), (actors["unassigned"][0], 403), (actors["researcher"][0], 403)):
        assert client.get(path).status_code == code
        assert client.post(path, json=payload).status_code == code
    assert clinician.get(f"/patients/{patient}").status_code == 200
    assert clinician.get(f"/patients/{other}").status_code == 403
    assert clinician.post(f"/patients/{other}/medical-history/entries", json=payload).status_code == 403
    assert clinician.put(f"/auth/patients/{other}/assignments", json={"username": author, "allowed": True}).status_code == 403
    assert clinician.patch(f"/patients/{patient}", json={"age": 42}).status_code == 403
    assert admin.post(path, json=payload).status_code == 403
    assert clinician.post(f"/digital-twin/{patient}/vitals", json={"vital_type":"heart_rate","value":70,"unit":"bpm"}).status_code == 403
    assert admin.post(f"/digital-twin/{patient}/events", json={"event_type":"manual_entry","title":"synthetic"}).status_code == 422
    assert clinician.post(path, json=payload).json()["author"] == author
    assert admin.put(f"/auth/patients/{patient}/assignments", json={"username": author, "allowed": False}).status_code == 200
    assert clinician.post(path, json=payload).status_code == 403


def test_all_manual_entry_types_and_metadata_persist(clinic):
    actors, patient, _, _ = clinic
    clinician, author = actors["clinician"]
    admin, _ = actors["admin"]
    root = f"/patients/{patient}/medical-history"
    details = [
        {"kind": "history", "description": "Synthetic past history"},
        {"kind": "diagnosis", "name": "Synthetic existing diagnosis", "code": "local-example"},
        {"kind": "allergy", "substance": "Synthetic agent", "reactions": ["Recorded rash"]},
        {"kind": "medication", "name": "Synthetic medication", "status": "clinician_confirmed_active",
         "dose": "documented dose", "route": "oral", "frequency": "documented frequency"},
        {"kind": "medication", "name": "Historical synthetic medication", "status": "historical"},
        {"kind": "vital", "code": "heart_rate", "value": 70, "unit": "bpm"},
        {"kind": "lab", "name": "Arbitrary synthetic analyte", "numeric_result": 4.5, "unit": "mmol/L",
         "reference_interval": "fixture interval", "specimen": "synthetic specimen",
         "collected_at": "2026-01-01T10:00:00Z", "reported_at": "2026-01-01T12:00:00Z"},
        {"kind": "lab", "name": "Qualitative synthetic assay", "textual_result": "not detected"},
        {"kind": "note", "text": "Synthetic clinical text"},
    ]
    for item in details:
        payload = entry(item)
        result = clinician.post(root + "/entries", json=payload)
        assert result.status_code == 200, result.text
        assert result.json()["author"] == author
        assert clinician.post(root + "/entries", json=payload).json() == result.json()
    with engine.connect() as conn:
        twin = conn.execute(text("SELECT twin FROM medtwin_patients WHERE patient_id=:patient"),
                            {"patient": patient}).scalar_one()
    assert len(twin["clinical_events"]) == len(details)
    assert not twin["patient"]["current_medications"] and not twin["vital_signs"]
    assert len(clinician.get(root).json()) == len(details)
    changed = admin.patch(f"/patients/{patient}", json={"display_name": "Synthetic renamed", "age": 42, "notes": None})
    assert changed.status_code == 200
    assert clinician.get(f"/digital-twin/{patient}").json()["patient"]["age"] == 42
    summary = clinician.get(f"/digital-twin/{patient}/summary").json()
    assert len(summary["current_manual_entries"]) == len(details)
    assert admin.patch(f"/patients/{patient}", json={"patient_id": "override"}).status_code == 422
    assert admin.patch(f"/patients/{patient}", json={"age": None}).status_code == 422


def test_corrections_validation_and_atomic_audit(clinic):
    actors, patient, _, _ = clinic
    clinician, author = actors["clinician"]
    path = f"/patients/{patient}/medical-history/entries"
    details = {"kind": "vital", "code": "heart_rate", "value": 70, "unit": "bpm"}
    initial = entry(details)
    for invalid in (entry({**details, "unit": "mmHg"}),
                    entry(details, occurred_at="2026-01-02T10:00:00"),
                    entry(details, occurred_at="2099-01-02T10:00:00Z"),
                    entry({"kind":"lab","name":"synthetic","numeric_result":1,"textual_result":"invalid"}),
                    entry({"kind":"lab","name":"Glucose","code":"glucose","numeric_result":1,"unit":"bpm"}),
                    entry(details, author="untrusted")):
        assert clinician.post(path, json=invalid).status_code == 422
    assert clinician.post(path, json=initial).status_code == 200
    assert clinician.post(path, json={**initial, "title": "different"}).status_code == 409
    assert clinician.post(path, json=entry(details, corrects_event_id=str(uuid4()))).status_code == 422
    revised = [entry({**details, "value": value}, corrects_event_id=initial["event_id"]) for value in (71, 72)]
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda item: clinician.post(path, json=item), revised))
    assert sorted(item.status_code for item in results) == [200, 409]
    current, = clinician.get(path, params={"current_only": True}).json()
    assert current["corrects_event_id"] == initial["event_id"]
    original = next(item for item in clinician.get(path).json() if item["event_id"] == initial["event_id"])
    assert original["superseded_by"] == current["event_id"] and original["details"]["value"] == 70
    with engine.connect() as conn:
        audits = conn.execute(text("SELECT count(*) FROM medtwin_access_audit WHERE patient_id=:patient "
                                   "AND username=:author AND action LIKE 'POST %/medical-history/entries' AND status=200"),
                              {"patient": patient, "author": author}).scalar_one()
    assert audits == 2


def test_failed_audit_rolls_back_manual_entry(clinic, monkeypatch):
    actors, patient, _, _ = clinic
    clinician, _ = actors["clinician"]
    path = f"/patients/{patient}/medical-history/entries"

    def fail(*args, **kwargs):
        raise RuntimeError("synthetic audit failure")

    with monkeypatch.context() as patch:
        patch.setattr(workspace, "audit_mutation", fail)
        with pytest.raises(RuntimeError, match="synthetic audit failure"):
            clinician.post(path, json=entry({"kind": "note", "text": "Rollback check"}))
    assert clinician.get(path).json() == []
    with engine.connect() as conn:
        assert conn.execute(text("SELECT twin FROM medtwin_patients WHERE patient_id=:patient"),
                            {"patient": patient}).scalar_one() is None
