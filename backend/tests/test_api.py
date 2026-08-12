import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_predict_endpoint_returns_explanation():
    payload = {
        "age": 62,
        "bmi": 31.2,
        "systolic_bp": 158,
        "cholesterol": 245,
        "glucose": 160,
        "smoking": 1,
        "exercise": 0,
        "family_history": 1,
    }

    response = client.post("/predict/heart-disease", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["schema_version"] == "1.0"
    assert data["condition"]["id"] == "heart-disease"
    assert data["prediction"]["label"] in {"Low Risk", "High Risk"}
    assert 0 <= data["prediction"]["confidence_percent"] <= 100
    assert 0 <= data["trust"]["score"] <= 100
    assert data["trust"]["summary"]
    assert data["prediction_id"]
    assert data["clinician_review"]["status"] == "pending"
    assert len(data["top_contributors"]) > 0
    assert data["recommendation"]
    assert data["clinical_summary"]


def test_conditions_catalog_lists_supported_models():
    response = client.get("/conditions")
    assert response.status_code == 200
    conditions = response.json()
    assert len(conditions) == 7
    assert {condition["id"] for condition in conditions} >= {"heart-disease", "diabetes", "sepsis"}
    assert all(condition["endpoint"].startswith("/predict/") for condition in conditions)


def test_prediction_rejects_invalid_clinical_input():
    payload = {
        "age": 62, "bmi": 31.2, "systolic_bp": 158, "cholesterol": 245,
        "glucose": 160, "smoking": 2, "exercise": 0, "family_history": 1,
    }
    response = client.post("/predict/heart-disease", json=payload)
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][-1] == "smoking"


def test_prediction_can_be_clinician_reviewed():
    prediction = client.post("/predict/heart-disease", json={
        "age": 62, "bmi": 31.2, "systolic_bp": 158, "cholesterol": 245,
        "glucose": 160, "smoking": 1, "exercise": 0, "family_history": 1,
    }).json()
    response = client.post(
        f"/predictions/{prediction['prediction_id']}/clinician-review",
        json={"clinician_id": "demo-clinician", "decision": "accepted", "note": "Reviewed for demo."},
    )
    assert response.status_code == 200
    review = response.json()["clinician_review"]
    assert review["status"] == "accepted"
    assert review["clinician_id"] == "demo-clinician"


def test_demo_patient_collects_prediction_timeline():
    patient_response = client.post("/patients", json={
        "display_name": "Demo patient", "age": 62, "sex": "not_recorded",
    })
    assert patient_response.status_code == 201
    patient_id = patient_response.json()["patient_id"]

    prediction_response = client.post("/predict/heart-disease", json={
        "patient_id": patient_id,
        "age": 62, "bmi": 31.2, "systolic_bp": 158, "cholesterol": 245,
        "glucose": 160, "smoking": 1, "exercise": 0, "family_history": 1,
    })
    assert prediction_response.status_code == 200
    assert prediction_response.json()["patient_id"] == patient_id

    timeline_response = client.get(f"/patients/{patient_id}")
    assert timeline_response.status_code == 200
    timeline = timeline_response.json()
    assert timeline["patient"]["display_name"] == "Demo patient"
    assert len(timeline["predictions"]) == 1
    assert timeline["predictions"][0]["condition"]["id"] == "heart-disease"
