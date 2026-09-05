from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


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
