from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.main import app
from conftest import test_client as make_client


def test_history_merges_consultations_chart_and_unverified_reports():
    client = make_client(app)
    patient = str(uuid4())
    anchor = datetime.now(timezone.utc) - timedelta(days=3)
    record = {"patient_id": patient, "age": 50, "conditions": ["synthetic diagnosis"],
              "encounter_date": anchor.isoformat(), "labs": {"egfr": 25}}
    for _ in range(2):
        assert client.post("/ehr/import", json={"records": [record]}).status_code == 200
    root = f"/patients/{patient}/medical-history"
    for offset, title in ((2, "Second consultation"), (1, "First consultation")):
        payload = {"event_id": str(uuid4()), "occurred_at": (anchor + timedelta(days=offset)).isoformat(),
                   "title": title, "diagnoses": ["synthetic finding"]}
        first = client.post(root + "/consultations", json=payload)
        assert first.status_code == 200, first.text
        assert client.post(root + "/consultations", json=payload).json() == first.json()
        assert client.post(root + "/consultations", json={**payload, "title": "Changed"}).status_code == 409
    report = {"event_id": str(uuid4()), "occurred_at": (anchor + timedelta(days=2)).isoformat(),
              "title": "Synthetic home report", "observation_name": "egfr", "value": 95,
              "document_reference": str(uuid4())}
    submission = client.post(root + "/patient-reports", json=report)
    assert submission.status_code == 200, submission.text
    assert submission.json()["verification_status"] == "patient_reported"
    correction = {**report, "event_id": str(uuid4()), "value": None, "corrects_event_id": report["event_id"]}
    assert client.post(root + "/patient-reports", json=correction).status_code == 200
    history = client.get(root).json()
    assert [row["data"]["title"] for row in history if row["event_type"] == "consultation"] == [
        "First consultation", "Second consultation",
    ]
    assert len([row for row in history if row["event_type"] == "lab_result"]) == 1
    assert any(row.get("corrects_event_id") == report["event_id"] and row["data"]["value"] is None for row in history)
    assert any(row["event_type"] == "document_reference" for row in history)
    assessment = client.post(f"/digital-twin/{patient}/medications/assess",
                             json={"medication_name": "metformin", "egfr": 95}).json()
    assert assessment["contraindications"]
    assert any("Submitted egfr" in warning for warning in assessment["context_warnings"])
    measured_at = (anchor + timedelta(days=1)).isoformat()
    for value, unit in ((23, "mL/min/1.73m2"), (95, "mL/min/1.73m2"), (2, "unknown unit")):
        assert client.post(f"/digital-twin/{patient}/vitals", json={
            "vital_type": "egfr", "measured_at": measured_at, "value": value, "unit": unit,
        }).status_code == 200
    updated_history = client.get(root).json()
    assert not any(row["event_type"] == "vitals" for row in updated_history)
    labs = [row for row in updated_history if row["event_type"] == "lab_result"]
    assert len({row["event_id"] for row in labs}) == len(labs) == 4
    assert any("different_units_at_same_time" in row["quality_flags"] for row in labs)
    assert any("conflicting_values_at_same_time" in row["quality_flags"] for row in labs)


def test_medication_dates_reconcile_and_preserve_a_saved_alert():
    client = make_client(app)
    patient = str(uuid4())
    now = datetime.now(timezone.utc)
    assert client.post("/ehr/import", json={"records": [{
        "patient_id": patient, "age": 50, "encounter_date": (now - timedelta(days=3)).isoformat(),
        "medication_history": [{"drug_name": "warfarin", "stopped_at": (now + timedelta(days=2)).isoformat()},
                               {"drug_name": "metformin", "started_at": (now + timedelta(days=1)).isoformat()}],
    }]}).status_code == 200
    route = f"/digital-twin/{patient}/medications"
    assert client.get(route + "/context").json()["current_medications"] == ["warfarin"]
    saved = client.post(route + "/checks", json={"check_id": str(uuid4()), "medication_name": "amoxicillin"})
    assert saved.status_code == 200, saved.text
    assert saved.json()["assessment"]["interactions"]
    stop = client.post(route, json={"drug_name": "warfarin", "dose": "", "route": "", "frequency": "",
                                   "event_type": "medication_stop", "stopped_at": (now - timedelta(days=1)).isoformat()})
    assert stop.status_code == 200, stop.text
    assert client.get(route + "/context").json()["current_medications"] == []
    assert client.get(route + "/checks").json() == [saved.json()]
    history = client.get(f"/patients/{patient}/medication-history").json()
    assert any(row["event_type"] == "medication_stop" for row in history)
    assert any(row["event_type"] == "medication_check" for row in history)
