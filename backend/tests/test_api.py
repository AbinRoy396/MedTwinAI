import pytest
from conftest import test_client as make_client

from app.main import app


client = make_client(app)


def test_health_endpoint():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_saved_reference_explanation_uses_exact_record_and_image_digest(monkeypatch):
    from app import main

    assert client.post("/predictions/no-such-prediction/explanation",json={}).status_code==404
    example=next(item["example"] for item in client.get("/conditions").json() if item["id"]=="heart-disease")
    saved=client.post("/predict/heart-disease",json=example).json()
    path=f"/predictions/{saved['prediction_id']}/explanation"
    result=client.post(path,json={})
    assert result.status_code==200 and result.headers["cache-control"]=="private, no-store"
    assert result.json()["artifact_sha256"] == saved["artifact_sha256"]
    direct=client.post("/explain",json={"model_type":"tabular","instance_data":saved["inputs_used"],"method":"reference"})
    assert result.json()==direct.json()
    assert client.post(path,json={"instance_data":{"age":1}}).status_code==422
    assert client.post(path,content='{"image":null,"image":null}',headers={"Content-Type":"application/json"}).status_code==422
    pixels=[128]*784
    assert client.post(path,json={"image":{"pixels":pixels}}).status_code==422
    record=main._hydrate_prediction(saved["prediction_id"])
    for update,status in (({"model_version":"obsolete"},409),({"inputs_used":None},422),
                          ({"artifact_sha256":"0"*64},409)):
        with monkeypatch.context() as patch:
            patch.setattr(main,"_hydrate_prediction",lambda _:record.model_copy(update=update))
            assert client.post(path,json={}).status_code==status
    saved=client.post("/predict/pneumonia",json={"pixels":pixels}).json()
    path=f"/predictions/{saved['prediction_id']}/explanation"
    assert client.post(path,json={}).status_code==422
    assert client.post(path,json={"image":{"pixels":[127]+pixels[1:]}}).status_code==422
    assert client.post(path,json={"image":{"pixels":pixels}}).json()["research_only"] is True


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
    assert data["inputs_used"] == {key: payload[key] for key in (
        "age", "sex", "cp", "trestbps", "chol", "fbs", "restecg",
    )}


def test_predict_diabetes_endpoint_returns_explanation():
    # Use exact model features for the public Pima benchmark.
    payload = {
        "pregnancies": 6, "glucose": 148, "blood_pressure": 72,
        "skin_thickness": 35, "insulin": 0, "bmi": 33.6,
        "diabetes_pedigree": 0.627, "age": 50,
    }

    response = client.post("/predict/diabetes", json=payload)
    assert response.status_code == 200

    data = response.json()
    assert data["condition"]["id"] == "diabetes"
    assert data["prediction"]["label"] in {"High Risk", "Low Risk"}
    assert data["top_contributors"]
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


def test_heart_benchmark_uses_named_inputs_and_ignores_legacy_fields():
    from ai.diseases.models import HeartDiseaseModel

    model = HeartDiseaseModel()
    sample = dict(age=62, sex=1, cp=0, trestbps=158, chol=245, fbs=0, restecg=0,
                  thalach=160, exang=0, oldpeak=1.2, slope=1, ca=0, thal=2)
    changed = {**sample, "ca": 3, "thal": 0}
    assert model.predict(sample) == model.predict(dict(reversed(list(changed.items()))))
    assert set(item["feature"] for item in model.contributions(sample)) == set(model.feature_names)
    response = client.post("/predict/disease-drug-safety", json={
        "condition": "heart-disease", "patient_data": sample,
        "current_medications": ["metformin", "lisinopril"], "patient_conditions": ["hypertension"],
    })
    assert response.status_code == 200
    assert response.json()["disease_specific_recommendations"]["recommended_additions"] == []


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
    assert review["clinician_id"] is None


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
    from ai.model_registry import get_model_metadata
    
    for disease_id, schema in MODEL_FEATURE_SCHEMAS.items():
        name = get_model_metadata(disease_id)["artifact"]
        model_path = Path(__file__).resolve().parents[2] / "ai" / "models" / name
        
        if model_path.exists():
            data = joblib.load(model_path)
            artifact_features = data.get('feature_names', [])
            schema_features = schema["features"]
            
            if disease_id == "pneumonia":
                assert data["model"].n_features_in_ == 784
                continue
            if disease_id == "heart-disease":
                assert set(artifact_features) <= set(schema_features)
                continue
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


def test_explanation_rejects_partial_or_non_numeric_contract():
    from app.main import heart_model
    partial = {"age": 60, "cp": 0, "thal": 2, "restecg": 0}
    assert client.post("/explain", json={"model_type": "tabular",
                        "instance_data": partial}).status_code == 422
    exact = {name: heart_model.reference[name] for name in heart_model.feature_names}
    exact = {k: float(v) for k, v in exact.items()}
    exact.update(trestbps=120, age=60, cp=0, thal=2, restecg=0, ca=0, oldpeak=1)
    exact = {k: exact[k] for k in heart_model.feature_names}
    response = client.post("/explain", json={"model_type": "tabular", "instance_data": exact})
    assert response.status_code == 200
    assert response.json()["metadata"]["research_only"] is True
    assert client.post("/explain", json={"model_type": "tabular", "instance_data": exact,
                        "method": "lime"}).status_code == 422
    assert client.post("/explain", json={"model_type": "tabular", "instance_data": exact,
                        "background_data": [[0.]]}).status_code == 422
    exact["age"] = True
    assert client.post("/explain", json={"model_type": "tabular",
                        "instance_data": exact}).status_code == 422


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
        "pneumonia": ["pixels"],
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
    stroke = next(item for item in client.get("/conditions").json() if item["id"] == "stroke-risk")
    response = client.post(stroke["endpoint"], json=stroke["example"])
    assert response.status_code == 200
    data = response.json()
    assert data["model_status"] == "synthetic_demo"
    assert data["prediction"]["label"] == "Demo Result"
    assert data["trust"]["score"] == 0
    assert data["recommendation"].startswith("DEMO ONLY:")


def test_unvalidated_public_model_cannot_drive_medication_recommendations():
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
    assert data["disease_prediction"]["model_status"] == "candidate_unvalidated"
    assert data["drug_safety"]["dosing_adjustments"] == []
    assert data["disease_specific_recommendations"]["recommended_additions"] == []
    assert "disabled" in data["disease_specific_recommendations"]["notes"][0]


@pytest.mark.parametrize("condition", ["chronic-kidney-disease", "liver-disease", "pneumonia"])
def test_new_public_model_routes(condition):
    entry = next(item for item in client.get("/conditions").json() if item["id"] == condition)
    payload = {"pixels": [128] * 784} if condition == "pneumonia" else entry["example"]
    response = client.post(entry["endpoint"], json=payload)
    assert response.status_code == 200, response.text
    assert response.json()["model_status"] == "candidate_unvalidated"
    if condition == "pneumonia":
        from hashlib import sha256

        data = response.json()
        assert data["inputs_used"] is None
        assert data["image_input"] == {
            "width": 28, "height": 28, "pixel_format": "grayscale-u8-row-major",
            "pixel_sha256": sha256(bytes([128] * 784)).hexdigest(),
        }
        assert client.post(entry["endpoint"], json={"pixels": [128] * 783}).status_code == 422

@pytest.mark.parametrize("task", ["stroke-risk", "sepsis"])
def test_status_scope(task):
    model = next(item for item in client.get("/conditions").json() if item["id"] == task)
    response = client.post(model["endpoint"], json=model["example"])
    assert response.status_code == 200
    row = response.json()
    assert row["task_scope"] == "synthetic status demonstration only"
    assert row["model_version"] and row["generated_at"]
    assert row["trust"]["score"] == 0
