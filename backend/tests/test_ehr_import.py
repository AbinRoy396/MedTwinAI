from uuid import uuid4

from conftest import test_client as make_client

from app import state_store
from app.main import app


client = make_client(app)


def test_imported_patient_keeps_reviewed_prediction_after_state_reload(monkeypatch, tmp_path):
    monkeypatch.setattr(state_store, "STATE_FILE", tmp_path / "demo.json")
    monkeypatch.setattr(state_store, "_STATE", state_store._empty_state())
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


def test_multiple_encounters_preserve_corrections_units_provenance_and_medication_events():
    patient_id = f"history-{uuid4()}"
    encounters = [
        {
            "patient_id": patient_id,
            "display_name": "History Example",
            "age": 70,
            "sex": "female",
            "medication_history": [{
                "drug_name": "warfarin",
                "dose": "5 mg",
                "event_type": "medication_start",
                "started_at": "2026-01-02T08:00:00Z",
            }],
            "encounter_date": "2026-01-02T08:00:00Z",
        },
        {
            "patient_id": patient_id,
            "allergy_status": "known",
            "allergy_records": [{
                "substance": "penicillin",
                "reactions": ["hives", "swelling"],
                "recorded_at": "2026-02-01T10:00:00Z",
                "source": "imported chart",
            }],
            "measurements": [
                {"name": "glucose", "value": 110, "unit": "mg/dL", "measured_at": "2026-02-01T09:00:00Z", "source": "lab import"},
                {"name": "weight", "value": 70, "unit": "kg", "measured_at": "2026-02-01T09:00:00Z"},
            ],
            "encounter_date": "2026-02-01T10:00:00Z",
        },
        {
            "patient_id": patient_id,
            "measurements": [
                {"name": "glucose", "value": 6.1, "unit": "mmol/L", "measured_at": "2026-02-02T09:00:00Z"},
                {"name": "glucose", "value": 114, "unit": "mg/dL", "measured_at": "2026-02-01T09:00:00Z", "source": "corrected lab"},
            ],
            "medication_history": [{
                "drug_name": "warfarin",
                "dose": "5 mg",
                "event_type": "medication_stop",
                "started_at": "2026-01-02T08:00:00Z",
                "stopped_at": "2026-02-02T11:00:00Z",
            }],
            "encounter_date": "2026-02-02T11:00:00Z",
        },
    ]
    for _ in range(2):
        response = client.post("/ehr/import", json={"records": encounters})
        assert response.status_code == 200, response.text

    twin = client.get(f"/digital-twin/{patient_id}").json()
    patient = twin["patient"]
    assert patient["display_name"] == "History Example"
    assert patient["age"] == 70
    assert patient["allergy_status"] == "known"
    assert patient["allergy_records"][0]["reactions"] == ["hives", "swelling"]
    glucose = [item for item in twin["vital_signs"] if item["vital_type"] == "glucose"]
    assert [(item["value"], item["unit"], item["source"]) for item in glucose] == [
        (110, "mg/dL", "lab import"),
        (114, "mg/dL", "corrected lab"),
        (6.1, "mmol/L", "ehr_import"),
    ]
    assert [item["measured_at"] for item in glucose[:2]] == [
        "2026-02-01T09:00:00Z", "2026-02-01T09:00:00Z",
    ]
    warfarin = [item for item in patient["current_medications"] if item["drug_name"] == "warfarin"]
    assert len(warfarin) == 2
    assert warfarin[0]["stopped_at"] == "2026-02-02T11:00:00Z"
    assert warfarin[1]["event_type"] == "medication_stop"
    context = client.get(f"/digital-twin/{patient_id}/medications/context").json()
    assert context["current_medications"] == []

    exported = client.get(f"/digital-twin/{patient_id}/export").json()
    assert exported["patient"]["allergy_records"][0]["source"] == "imported chart"
    exported_glucose = [item for item in exported["vital_signs"] if item["type"] == "glucose"]
    assert [(item["value"], item["unit"], item["source"]) for item in exported_glucose] == [
        (110, "mg/dL", "lab import"),
        (114, "mg/dL", "corrected lab"),
        (6.1, "mmol/L", "ehr_import"),
    ]
    assert all(item["recorded_at"] and item["source"] for item in exported["clinical_events"])


def test_explicit_none_known_allergy_status_is_distinct_from_unknown():
    none_known_id = f"allergy-none-{uuid4()}"
    unknown_id = f"allergy-unknown-{uuid4()}"
    for patient_id, record in (
        (none_known_id, {"allergy_status": "none_known", "allergies": ["none"]}),
        (unknown_id, {}),
    ):
        response = client.post("/ehr/import", json={"records": [{"patient_id": patient_id, **record}]})
        assert response.status_code == 200, response.text

    none_known = client.get(f"/digital-twin/{none_known_id}/medications/context").json()
    unknown = client.get(f"/digital-twin/{unknown_id}/medications/context").json()
    assert none_known["allergy_status"] == "none_known"
    assert "allergy entries" not in none_known["missing"]
    assert unknown["allergy_status"] == "unknown"
    assert "allergy entries" in unknown["missing"]


def test_older_allergy_status_cannot_replace_newer_status_after_reload(monkeypatch):
    patient_id = str(uuid4())
    medication_url = f"/digital-twin/{patient_id}/medications/assess"

    def import_encounter(date, **allergies):
        response = client.post("/ehr/import", json={"records": [{
            "patient_id": patient_id, "encounter_date": date, **allergies,
        }]})
        assert response.status_code == 200, response.text

    import_encounter("2026-09-02", allergies=["Coumadin"])
    import_encounter("2026-09-01", allergy_status="none_known")
    result = client.post(medication_url, json={"medication_name": "warfarin"}).json()
    assert result["allergy_status"] == "known"
    assert result["recorded_allergy_matches"] == ["Coumadin"]

    import_encounter("2026-09-04", allergy_status="none_known")
    import_encounter("2026-09-03", allergies=["Coumadin"])
    result = client.post(medication_url, json={"medication_name": "warfarin"}).json()
    assert result["allergy_status"] == "none_known"
    assert result["recorded_allergy_matches"] == []

    import_encounter("2026-09-05", allergies=["penicillin"])
    result = client.post(medication_url, json={"medication_name": "warfarin"}).json()
    assert result["allergy_status"] == "known"
    assert result["recorded_allergy_matches"] == []


def test_allergy_correction_and_equal_time_conflict():
    patient_id = str(uuid4())
    root = f"/digital-twin/{patient_id}"
    encounter = {"patient_id": patient_id, "encounter_date": "2026-09-02"}
    for encounter_data in ({"allergies": ["Coumadin"]}, {"allergy_status": "none_known"}):
        imported = client.post("/ehr/import", json={"records": [{**encounter, **encounter_data}]})
        assert imported.status_code == 200, imported.text
    context = client.get(f"{root}/medications/context").json()
    assert context["allergy_status"] == "known"
    record = context["allergy_records"][0]
    assert record["severity"] is None
    correction = {
        "previous": record, "reactions": ["Hives"], "severity": "Moderate",
        "recorded_at": "2026-09-02T09:15:00Z", "source": "Chart review",
    }
    url = f"{root}/allergy-records/0"
    updated = client.patch(url, json=correction)
    assert updated.status_code == 200, updated.text
    assert updated.json()["allergy_records"][0]["severity"] == "Moderate"
    assert client.patch(url, json=correction).status_code == 409
    exported = client.get(f"{root}/export").json()["patient"]["allergy_records"][0]
    assert exported["reactions"] == ["Hives"]
    assert exported["source"] == "Chart review"
    assert exported["severity"] == "Moderate"
