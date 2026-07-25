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
    assert data["prediction"] in {"Low Risk", "High Risk"}
    assert 0 <= data["confidence"] <= 100
    assert len(data["top_contributors"]) > 0
    assert data["recommendation"]
    assert data["explanation"]
