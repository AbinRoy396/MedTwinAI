from datetime import datetime, timedelta, timezone
from uuid import uuid4

from app.main import app
from conftest import test_client as make_client


def test_chart_rules_preserve_conflicting_renal_allergy_and_medication_evidence():
    client = make_client(app)
    patient = str(uuid4())
    response = client.post("/ehr/import", json={"records": [{
        "patient_id": patient, "age": 60, "conditions": ["severe hepatic impairment"],
        "current_medications": ["warfarin"], "allergies": ["amoxicillin"],
        "measurements": [
            {"name": "egfr", "value": 25, "unit": "mL/min/1.73m2",
             "measured_at": (datetime.now(timezone.utc) - timedelta(days=40)).isoformat()},
            {"name": "alt", "value": 99, "unit": "mg/dL"},
        ],
    }]})
    assert response.status_code == 200, response.text
    route = f"/digital-twin/{patient}/medications/assess"
    renal = client.post(route, json={"medication_name": "metformin", "egfr": 95, "labs": {"egfr": 95}}).json()
    assert renal["assessment_basis"] == "documented_chart"
    assert renal["contraindications"]
    assert any("older than 30 days" in item for item in renal["context_warnings"])
    assert any("incompatible unit" in item for item in renal["context_warnings"])
    assert any("Submitted egfr" in item for item in renal["context_warnings"])
    measurement_time = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    for value in (23, 95):
        recorded = client.post(f"/digital-twin/{patient}/vitals", json={
            "vital_type": "egfr", "value": value, "unit": "mL/min/1.73m2", "measured_at": measurement_time,
        })
        assert recorded.status_code == 200, recorded.text
    conflicting = client.post(route, json={"medication_name": "metformin"}).json()
    assert conflicting["contraindications"]
    assert any("conflicting values" in item for item in conflicting["context_warnings"])
    combination = client.post(route, json={
        "medication_name": "Augmentin", "current_medications": ["metformin"],
        "conditions": ["diabetes"], "allergies": [], "hepatic_impairment": "mild",
    }).json()
    assert combination["recorded_allergy_matches"] == ["amoxicillin"]
    assert combination["current_medications_considered"] == ["warfarin"]
    assert combination["conditions_considered"] == ["severe hepatic impairment"]
    assert combination["interactions"]
    assert all(any(field in item for item in combination["context_warnings"])
               for field in ("allergies", "current_medications", "conditions", "hepatic_impairment"))
    hepatic = client.post(route, json={"medication_name": "atorvastatin", "hepatic_impairment": "mild"}).json()
    assert any("hepatic" in item["condition"] for item in hepatic["contraindications"])
    assert client.post("/medications/scenario", json={"medication_name": "metformin", "patient_id": patient}).status_code == 422
    assert client.post("/medications/scenario", json={"medication_name": "metformin", "egfr": 95}).json()[
        "assessment_basis"] == "hypothetical"


def test_twin_keeps_categories_and_rejects_unsupported_counterfactuals():
    client = make_client(app)
    patient = client.post("/patients", json={"display_name": "Synthetic", "age": 60}).json()["patient_id"]
    example = next(item["example"] for item in client.get("/conditions").json() if item["id"] == "heart-disease")
    assert client.post("/predict/heart-disease", json={**example, "patient_id": patient}).status_code == 200
    root = f"/digital-twin/{patient}"
    trajectory = client.get(root + "/risk-trajectory/heart-disease").json()
    assert trajectory[0]["risk_score"] is None
    assert trajectory[0]["series_kind"] == "historical_model_category"
    before = client.get(root + "/medications/context").json()
    assert client.post(root + "/what-if", json={"name": "Synthetic", "condition_changes": ["diabetes"]}).status_code == 422
    response = client.post(root + "/what-if", json={
        "name": "Synthetic", "medication_changes": [{"action": "add", "drug": "metformin"}],
    })
    assert response.status_code == 200, response.text
    assert response.json()["predicted_risk_changes"] == {}
    assert response.json()["evidence_status"] == "experimental_unvalidated"
    assert client.get(root + "/medications/context").json() == before


def test_out_of_order_observation_updates_chart_without_rewriting_predictions():
    client = make_client(app)
    patient = client.post("/patients", json={"display_name": "Synthetic chronology", "age": 60}).json()["patient_id"]
    root = f"/digital-twin/{patient}"
    example = next(item["example"] for item in client.get("/conditions").json() if item["id"] == "heart-disease")
    assert client.post("/predict/heart-disease", json={**example, "patient_id": patient}).status_code == 200
    history = client.get(root + "/risk-trajectory/heart-disease").json()
    anchor = datetime.now(timezone.utc) - timedelta(days=3)
    for offset, value in ((2, 25), (0, 70), (1, 55)):
        response = client.post(root + "/vitals", json={
            "vital_type": "egfr", "unit": "mL/min/1.73m2", "value": value,
            "measured_at": (anchor + timedelta(days=offset)).isoformat(),
        })
        assert response.status_code == 200, response.text
    chart = client.get(root + "/export").json()
    assert [row["value"] for row in chart["vital_signs"]] == [70, 55, 25]
    assessment = client.post(root + "/medications/assess", json={"medication_name": "metformin"}).json()
    assert assessment["contraindications"]
    assert client.get(root + "/risk-trajectory/heart-disease").json() == history
    revised = client.post("/predict/heart-disease", json={**example, "trestbps": 135, "patient_id": patient})
    assert revised.status_code == 200, revised.text
    assert revised.json()["inputs_used"]["trestbps"] == 135
    points = client.get(root + "/risk-trajectory/heart-disease").json()
    assert points[:-1] == history and len(points) == 2


def test_no_catalog_finding_never_claims_safety():
    client = make_client(app)
    result = client.post("/drugs/safety/comprehensive", json={
        "drugs": ["gabapentin", "metformin"], "conditions": ["synthetic condition"],
    })
    assert result.status_code == 200, result.text
    assert result.json()["safety_level"] == "Undetermined"
    assert "does not establish medication safety" in result.json()["disclaimer"]


def test_disputed_contraindications_are_disabled_with_explicit_notices():
    client = make_client(app)
    for drug in ("Lipitor", "Coumadin"):
        conditions = ["active liver disease", "pregnancy", "breastfeeding"]
        scenario = client.post("/medications/scenario", json={"medication_name": drug, "conditions": conditions})
        assert scenario.status_code == 200, scenario.text
        assert not set(conditions) & {item["condition"] for item in scenario.json()["contraindications"]}
        assert any("disabled" in warning for warning in scenario.json()["context_warnings"])
        direct = client.post("/drugs/contraindications/check", json={"drug": drug, "conditions": conditions})
        assert direct.status_code == 200, direct.text
        assert not set(conditions) & {item["condition"] for item in direct.json()["contraindications_found"]}
        assert any("disabled" in warning for warning in direct.json()["warnings"])


def test_release_registry_api_cards_and_manifest_agree():
    from pathlib import Path

    from ai.model_artifacts import MODEL_ROOT, verified_artifact
    from ai.model_registry import MODEL_REGISTRY

    client = make_client(app)
    catalog = {row["id"]: row for row in client.get("/conditions").json()}
    assert catalog.keys() == MODEL_REGISTRY.keys()
    repo = Path(__file__).resolve().parents[2]
    for identifier, metadata in MODEL_REGISTRY.items():
        expected = "synthetic_demo" if identifier in {"stroke-risk", "sepsis"} else "candidate_unvalidated"
        assert metadata["status"] == catalog[identifier]["model_status"] == expected
        assert catalog[identifier]["warning"] == metadata["warning"]
        if (repo / "docs").is_dir():
            for field, index in (("model_card", "model_cards"), ("dataset_card", "dataset_cards")):
                card = repo / metadata[field]
                assert f"`{expected}`" in card.read_text(encoding="utf-8").splitlines()[2]
                assert card.name in (repo / "docs" / index / "README.md").read_text(encoding="utf-8")
        assert verified_artifact(MODEL_ROOT / metadata["artifact"]).getbuffer().nbytes > 0
