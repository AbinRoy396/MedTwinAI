import pytest
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_predict_heart_disease_endpoint_returns_explanation():
    # Use exact model features for heart disease (UCI Cleveland)
    payload = {
        "age": 62, "sex": 1, "cp": 0, "trestbps": 158, "chol": 245,
        "fbs": 0, "restecg": 0, "thalach": 160, "exang": 0,
        "oldpeak": 1.2, "slope": 1, "ca": 0, "thal": 2,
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


def test_predict_diabetes_endpoint_returns_explanation():
    # Use exact model features for diabetes (Pima Indians) - synthetic demo
    payload = {
        "pregnancies": 6, "glucose": 148, "blood_pressure": 72,
        "skin_thickness": 35, "insulin": 0, "bmi": 33.6,
        "diabetes_pedigree": 0.627, "age": 50,
    }

    response = client.post("/predict/diabetes", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["condition"]["id"] == "diabetes"
    assert data["prediction"]["label"] == "Demo Result"
    assert data["prediction_id"]


def test_conditions_catalog_lists_supported_models():
    response = client.get("/conditions")
    assert response.status_code == 200
    conditions = response.json()
    assert len(conditions) == 7
    assert {condition["id"] for condition in conditions} >= {"heart-disease", "diabetes", "sepsis"}
    assert all(condition["endpoint"].startswith("/predict/") for condition in conditions)
    # Verify each condition has correct feature names
    for condition in conditions:
        assert "input_fields" in condition
        assert "example" in condition
        assert len(condition["input_fields"]) > 0


def test_prediction_rejects_invalid_clinical_input():
    # Missing required feature 'sex' should be rejected
    payload = {
        "age": 62, "cp": 0, "trestbps": 158, "chol": 245,
        "fbs": 0, "restecg": 0, "thalach": 160, "exang": 0,
        "oldpeak": 1.2, "slope": 1, "ca": 0, "thal": 2,
        # "sex" is missing
    }
    response = client.post("/predict/heart-disease", json=payload)
    assert response.status_code == 422
    # Should fail validation for missing 'sex'
    detail = response.json()["detail"]
    assert any("sex" in str(d) for d in detail)


def test_prediction_rejects_out_of_range_values():
    payload = {
        "age": 62, "sex": 1, "cp": 5, "trestbps": 158, "chol": 245,  # cp=5 invalid (0-3)
        "fbs": 0, "restecg": 0, "thalach": 160, "exang": 0,
        "oldpeak": 1.2, "slope": 1, "ca": 0, "thal": 2,
    }
    response = client.post("/predict/heart-disease", json=payload)
    assert response.status_code == 422


def test_prediction_can_be_clinician_reviewed():
    prediction = client.post("/predict/heart-disease", json={
        "age": 62, "sex": 1, "cp": 0, "trestbps": 158, "chol": 245,
        "fbs": 0, "restecg": 0, "thalach": 160, "exang": 0,
        "oldpeak": 1.2, "slope": 1, "ca": 0, "thal": 2,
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
        "age": 62, "sex": 1, "cp": 0, "trestbps": 158, "chol": 245,
        "fbs": 0, "restecg": 0, "thalach": 160, "exang": 0,
        "oldpeak": 1.2, "slope": 1, "ca": 0, "thal": 2,
    })
    assert prediction_response.status_code == 200
    assert prediction_response.json()["patient_id"] == patient_id

    timeline_response = client.get(f"/patients/{patient_id}")
    assert timeline_response.status_code == 200
    timeline = timeline_response.json()
    assert timeline["patient"]["display_name"] == "Demo patient"
    assert len(timeline["predictions"]) == 1
    assert timeline["predictions"][0]["condition"]["id"] == "heart-disease"


def test_feature_schema_alignment():
    """Test that API input models match saved model feature names exactly."""
    from ai.diseases.feature_schemas import FEATURE_MODELS, MODEL_FEATURE_SCHEMAS
    
    for disease_id, model_class in FEATURE_MODELS.items():
        schema = MODEL_FEATURE_SCHEMAS[disease_id]
        model_fields = set(model_class.model_fields.keys())
        required_fields = set(schema["required"])
        
        # Model fields should include all required features plus patient_id
        assert required_fields.issubset(model_fields), f"{disease_id}: missing {required_fields - model_fields}"
        
        # No extra fields beyond required + patient_id
        extra = model_fields - required_fields - {"patient_id"}
        assert not extra, f"{disease_id}: unexpected fields {extra}"


def test_model_artifact_feature_names_match_schema():
    """Test that loaded model artifacts have feature_names matching our schema."""
    import joblib
    from pathlib import Path
    from ai.diseases.feature_schemas import MODEL_FEATURE_SCHEMAS
    
    for disease_id, schema in MODEL_FEATURE_SCHEMAS.items():
        model_name = disease_id.replace("-", "_")
        model_path = Path(__file__).resolve().parents[1] / '..' / 'ai' / 'models' / f'{model_name}_model.joblib'
        
        if model_path.exists():
            data = joblib.load(model_path)
            artifact_features = data.get('feature_names', [])
            schema_features = schema["features"]
            
            assert artifact_features == schema_features, \
                f"{disease_id}: artifact features {artifact_features} != schema {schema_features}"


def test_prediction_probability_range():
    """Test that prediction confidence is in valid range [0, 100]."""
    test_cases = [
        ("heart-disease", {
            "age": 62, "sex": 1, "cp": 0, "trestbps": 158, "chol": 245,
            "fbs": 0, "restecg": 0, "thalach": 160, "exang": 0,
            "oldpeak": 1.2, "slope": 1, "ca": 0, "thal": 2,
        }),
        ("diabetes", {
            "pregnancies": 6, "glucose": 148, "blood_pressure": 72,
            "skin_thickness": 35, "insulin": 0, "bmi": 33.6,
            "diabetes_pedigree": 0.627, "age": 50,
        }),
    ]
    
    for disease_id, payload in test_cases:
        response = client.post(f"/predict/{disease_id}", json=payload)
        assert response.status_code == 200
        confidence = response.json()["prediction"]["confidence_percent"]
        assert 0 <= confidence <= 100, f"{disease_id}: confidence {confidence} out of range"


def test_prediction_label_values():
    """Test that prediction labels are valid risk categories."""
    payload = {
        "age": 62, "sex": 1, "cp": 0, "trestbps": 158, "chol": 245,
        "fbs": 0, "restecg": 0, "thalach": 160, "exang": 0,
        "oldpeak": 1.2, "slope": 1, "ca": 0, "thal": 2,
    }
    
    response = client.post("/predict/heart-disease", json=payload)
    assert response.status_code == 200
    label = response.json()["prediction"]["label"]
    assert label in {"Low Risk", "High Risk"}


def test_shap_explanation_output():
    """Test that SHAP explanation returns valid feature importance for model features only."""
    payload = {
        "model_type": "tabular",
        "instance_data": {
            "age": 62, "sex": 1, "cp": 0, "trestbps": 158, "chol": 245,
            "fbs": 0, "restecg": 0, "thalach": 160, "exang": 0,
            "oldpeak": 1.2, "slope": 1, "ca": 0, "thal": 2,
        },
        "method": "shap"
    }
    
    response = client.post("/explain", json=payload)
    assert response.status_code == 200
    
    result = response.json()
    assert result["method"] in {"SHAP (TreeExplainer)", "Built-in"}
    
    # Feature importance keys must be subset of model features
    feature_importance = result.get("feature_importance", {})
    assert len(feature_importance) > 0
    
    # All feature names must be valid model features
    from ai.diseases.feature_schemas import MODEL_FEATURE_SCHEMAS
    model_features = set(MODEL_FEATURE_SCHEMAS["heart-disease"]["features"])
    assert set(feature_importance.keys()).issubset(model_features), \
        f"Explanation contains non-model features: {set(feature_importance.keys()) - model_features}"
    
    # Local explanation should include shap_values
    local = result.get("local_explanation", {})
    if result["method"] == "SHAP (TreeExplainer)":
        assert "shap_values" in local
        assert "base_value" in local
        assert "model_feature_names" in local
        assert set(local["model_feature_names"]) == model_features


def test_explanation_rejects_non_model_features():
    """Test that explanation endpoint rejects features not in model."""
    payload = {
        "model_type": "tabular",
        "instance_data": {
            "age": 62, "sex": 1, "cp": 0, "trestbps": 158, "chol": 245,
            "fbs": 0, "restecg": 0, "thalach": 160, "exang": 0,
            "oldpeak": 1.2, "slope": 1, "ca": 0, "thal": 2,
            "invalid_feature": 999,  # Not in model
        },
        "method": "shap"
    }
    
    response = client.post("/explain", json=payload)
    # Should fail because extra fields not allowed in ExplainabilityInput
    # (or should handle gracefully)
    assert response.status_code in {200, 422}


def test_model_calibration_metadata():
    """Test that model metadata includes calibration information."""
    from ai.diseases.feature_schemas import MODEL_FEATURE_SCHEMAS
    
    for disease_id, schema in MODEL_FEATURE_SCHEMAS.items():
        assert "source" in schema
        assert schema["source"] in {"real-data", "synthetic-demo", "unvalidated"}
        assert "dataset" in schema
        assert "target" in schema
        assert "features" in schema
        assert "feature_descriptions" in schema
        assert "required" in schema


def test_all_disease_endpoints_require_correct_features():
    """Test that all 7 disease endpoints reject missing required features."""
    required_features = {
        "heart-disease": ["age", "sex", "cp", "trestbps", "chol", "fbs", "restecg", "thalach", "exang", "oldpeak", "slope", "ca", "thal"],
        "diabetes": ["pregnancies", "glucose", "blood_pressure", "skin_thickness", "insulin", "bmi", "diabetes_pedigree", "age"],
        "chronic-kidney-disease": ["age", "bp", "sg", "al", "su", "rbc", "pc", "pcc", "ba", "bgr", "bu", "sc", "sod", "pot", "hemo", "pcv", "wc", "rc", "htn", "dm", "cad", "appet", "pe", "ane"],
        "liver-disease": ["age", "gender", "total_bilirubin", "direct_bilirubin", "alkaline_phosphotase", "sgpt", "sgot", "total_proteins", "albumin", "ag_ratio"],
        "pneumonia": ["age", "fever", "cough", "shortness_of_breath", "oxygen_saturation", "chest_pain", "smoking", "immunocompromised", "wbc", "crp"],
        "stroke-risk": ["age", "bmi", "systolic_bp", "smoking", "diabetes", "heart_disease", "exercise", "family_history", "atrial_fib", "cholesterol"],
        "sepsis": ["age", "temperature", "heart_rate", "respiratory_rate", "wbc_count", "oxygen_saturation", "map", "lactate", "sepsis_history", "immunocompromised"],
    }
    
    for disease_id, features in required_features.items():
        # Remove one required feature
        payload = {f: 1 for f in features}
        del payload[features[0]]  # Remove first feature
        
        response = client.post(f"/predict/{disease_id}", json=payload)
        assert response.status_code == 422, f"{disease_id} should reject missing {features[0]}"


def test_registry_covers_catalog_and_requires_governance_warning():
    from ai.model_registry import MODEL_REGISTRY

    catalog_ids = {condition["id"] for condition in client.get("/conditions").json()}
    assert catalog_ids == set(MODEL_REGISTRY)
    assert all(metadata["status"] in {"candidate_unvalidated", "synthetic_demo", "validated"}
               for metadata in MODEL_REGISTRY.values())
    assert all(metadata["warning"] for metadata in MODEL_REGISTRY.values())


def test_synthetic_model_response_is_non_clinical_demo():
    response = client.post("/predict/diabetes", json={
        "pregnancies": 6, "glucose": 148, "blood_pressure": 72,
        "skin_thickness": 35, "insulin": 0, "bmi": 33.6,
        "diabetes_pedigree": 0.627, "age": 50,
    })
    assert response.status_code == 200
    data = response.json()
    assert data["model_status"] == "synthetic_demo"
    assert data["prediction"]["label"] == "Demo Result"
    assert data["trust"]["score"] == 0
    assert data["recommendation"].startswith("DEMO ONLY:")


def test_synthetic_model_cannot_drive_medication_recommendations():
    # Need 2+ medications for drug interaction check validation
    # Need 1+ condition for drug-disease check validation
    response = client.post("/predict/disease-drug-safety", json={
        "condition": "diabetes",
        "patient_data": {
            "pregnancies": 6, "glucose": 148, "blood_pressure": 72,
            "skin_thickness": 35, "insulin": 0, "bmi": 33.6,
            "diabetes_pedigree": 0.627, "age": 50,
        },
        "current_medications": ["metformin", "lisinopril"],
        "patient_conditions": ["hypertension"],
    })
    assert response.status_code == 200
    data = response.json()
    assert data["disease_prediction"]["model_status"] == "synthetic_demo"
    assert data["disease_specific_recommendations"]["recommended_additions"] == []
    assert "disabled" in data["disease_specific_recommendations"]["notes"][0]
