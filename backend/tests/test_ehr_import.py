from fastapi.testclient import TestClient

from ai.digital_twin import models
from app import main, state_store
from app.main import app


client = TestClient(app)


def test_imported_patient_keeps_reviewed_prediction_after_state_reload(monkeypatch, tmp_path):
    monkeypatch.setattr(state_store, "STATE_FILE", tmp_path / "demo.json")
    monkeypatch.setattr(state_store, "_STATE", state_store._empty_state())
    for name in ("PATIENTS", "PATIENT_TIMELINES", "PREDICTIONS"):
        monkeypatch.setattr(main, name, {})
    monkeypatch.setattr(models, "DIGITAL_TWINS", {})
    monkeypatch.setattr(main, "DIGITAL_TWINS", models.DIGITAL_TWINS)
    batch = {
        "format": "json",
        "records": [
            {
                "patient_id": "test-primary", "display_name": "Demo One",
                "vitals": {"heart_rate": 70}, "current_medications": ["metformin"],
                "encounter_date": "2026-09-01",
            },
            {"patient_id": "test-secondary", "display_name": "Demo Two"},
        ],
    }
    for _ in range(2):
        assert client.post("/ehr/import", json=batch).status_code == 200
    newer = client.post("/ehr/import", json={"records": [{
        "patient_id": "test-primary", "display_name": "Demo One",
        "vitals": {"heart_rate": 74}, "encounter_date": "2026-09-02",
    }]})
    assert newer.status_code == 200
    manual = client.post("/digital-twin/test-primary/events", json={
        "event_type": "clinical_note", "title": "Demo follow-up",
    })
    assert manual.status_code == 200

    catalog = client.get("/conditions").json()
    example = next(item["example"] for item in catalog if item["id"] == "heart-disease")
    response = client.post("/predict/heart-disease", json={**example, "patient_id": "test-primary"})
    assert response.status_code == 200
    prediction = response.json()
    assert prediction["clinician_review"]["status"] == "pending"
    review = client.post(f"/predictions/{prediction['prediction_id']}/clinician-review", json={
        "clinician_id": "demo-reviewer",
        "decision": "needs_more_information",
    })
    assert review.status_code == 200

    main.PATIENTS.clear()
    main.PATIENT_TIMELINES.clear()
    main.PREDICTIONS.clear()
    main.DIGITAL_TWINS.clear()
    monkeypatch.setattr(state_store, "_STATE", state_store._read_state())
    history = client.get("/patients/test-primary")
    assert history.status_code == 200
    assert history.json()["predictions"] == [review.json()]
    assert history.json()["predictions"][0]["clinician_review"]["status"] == "needs_more_information"
    twin = client.get("/digital-twin/test-primary").json()
    assert [vital["value"] for vital in twin["vital_signs"]] == [70, 74]
    assert len(twin["patient"]["current_medications"]) == 1
    assert [event["title"] for event in twin["clinical_events"]] == [
        "Imported EHR encounter", "Imported EHR encounter", "Demo follow-up",
    ]
    assert len(twin["risk_trajectories"]["heart-disease"]) == 1
    other_history = client.get("/patients/test-secondary")
    assert other_history.status_code == 200
    assert other_history.json()["predictions"] == []


def test_ehr_csv_import_creates_patient_records():
    csv_text = """patient_id,display_name,age,sex,conditions,current_medications,labs,vitals,allergies,encounter_date
pt-import-1,Jane Doe,72,female,"heart-disease;diabetes","metformin;lisinopril","egfr:52;glucose:118","systolic_bp:136;heart_rate:74","penicillin","2026-09-01T09:00:00Z"
pt-import-2,John Smith,61,male,"ckd;atrial fibrillation","warfarin;atorvastatin","egfr:44;inr:3.2","systolic_bp:142;heart_rate:81","none","2026-09-02T09:00:00Z"
"""

    response = client.post("/ehr/import", json={"format": "csv", "csv_text": csv_text})
    assert response.status_code == 200
    data = response.json()
    assert data["ingested_records"] == 2
    assert len(data["patient_ids"]) == 2

    patient_response = client.get("/patients")
    assert patient_response.status_code == 200
    patient_ids = [patient["patient_id"] for patient in patient_response.json()]
    for patient_id in data["patient_ids"]:
        assert patient_id in patient_ids
        for params in ({}, {"days_back": 0}):
            summary = client.get(f"/digital-twin/{patient_id}/summary", params=params)
            assert summary.status_code == 200


def test_ehr_json_import_handles_realistic_hospital_fields():
    response = client.post(
        "/ehr/import",
        json={
            "format": "json",
            "records": [{
                "patient_id": "ehr-json-1",
                "display_name": "Alice Example",
                "age": 68,
                "sex": "F",
                "diagnoses": ["heart failure", "diabetes"],
                "medications": "metformin | lisinopril",
                "lab_results": "egfr:52;creatinine:1.4|albumin:3.6",
                "vital_signs": "systolic_bp:136;heart_rate:74|oxygen_saturation:95",
                "allergies": ["penicillin"],
                "medication_history": [
                    {"drug_name": "metformin", "dose": "500mg", "started_at": "2024-01-09T00:00:00Z"}
                ],
                "encounter_date": "2026-09-01T09:00:00Z",
            }],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ingested_records"] == 1
    assert data["patient_ids"][0] == "ehr-json-1"
    assert "heart failure" in data["patients"][0]["conditions"]
    assert "metformin" in data["patients"][0]["active_medications"]


def test_ehr_import_rejects_invalid_encounter_date_before_saving_batch():
    response = client.post("/ehr/import", json={
        "records": [
            {"patient_id": "invalid-date-batch-first", "encounter_date": "2026-09-01"},
            {"patient_id": "invalid-date-batch-second", "encounter_date": "yesterday"},
        ],
    })
    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid encounter date in record 2."
    assert client.get("/patients/invalid-date-batch-first").status_code == 404


def test_ehr_import_normalizes_malformed_age_and_deduplicates_values():
    response = client.post(
        "/ehr/import",
        json={
            "format": "json",
            "records": [{
                "patient_id": "ehr-json-2",
                "display_name": "Bob Example",
                "age": "72y",
                "sex": "male",
                "diagnoses": ["heart disease", "heart disease", "diabetes"],
                "medications": ["metformin", "metformin", "lisinopril"],
                "vital_signs": {"systolic_bp": 136, "heart_rate": 74},
                "lab_results": {"egfr": 52, "glucose": 118},
                "allergies": "none",
                "encounter_date": "2026-09-02T09:00:00Z",
            }],
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["ingested_records"] == 1
    patient_summary = data["patients"][0]
    assert patient_summary["display_name"] == "Bob Example"
    assert "heart disease" in patient_summary["conditions"]
    assert "diabetes" in patient_summary["conditions"]
    assert patient_summary["active_medications"].count("metformin") == 1
    assert patient_summary["active_medications"].count("lisinopril") == 1
