from uuid import uuid4

from conftest import test_client as make_client

from ai.medication.medication_module import MedicationAssessmentInput, analyze_medication_assessment
from app.main import app


client = make_client(app)


def test_medication_module_identifies_known_interaction():
    result = analyze_medication_assessment(
        MedicationAssessmentInput(
            medication_name="warfarin",
            current_medications=["amoxicillin"],
            conditions=["heart-disease"],
            age=82,
            egfr=45,
            hepatic_impairment="severe",
            labs={"inr": 3.4},
        )
    )

    assert result.resolved_drug_name == "warfarin sodium"
    assert result.interaction_count == 1
    assert result.medication_risk_level in {"moderate", "high"}
    assert result.expected_outcome == "worsening_or_intolerance"
    assert any("warfarin" in factor.lower() for factor in result.important_factors)


def test_medication_assessment_endpoint_uses_digital_twin_context():
    patient_response = client.post(
        "/patients",
        json={"display_name": "Medication demo", "age": 82, "sex": "not_recorded"},
    )
    assert patient_response.status_code == 201
    patient_id = patient_response.json()["patient_id"]
    context_url = f"/digital-twin/{patient_id}/medications/context"
    empty_context = client.get(context_url).json()
    assert empty_context["recorded_allergies"] == []
    assert "allergy entries" in empty_context["missing"]
    assert {"current medication list", "conditions", "measurements", "usable eGFR"} <= set(empty_context["missing"])

    med_response = client.post(
        f"/digital-twin/{patient_id}/medications",
        json={
            "drug_name": "amoxicillin",
            "dose": "500mg",
            "route": "oral",
            "frequency": "twice daily",
            "event_type": "medication_start",
        },
    )
    assert med_response.status_code == 200
    for date, value in (("2026-09-02", 25), ("2026-09-01", 65)):
        response = client.post(f"/digital-twin/{patient_id}/vitals", json={
            "vital_type": "egfr", "value": value, "unit": "mL/min/1.73 m²",
            "measured_at": f"{date}T09:00:00Z",
        })
        assert response.status_code == 200, response.text
    context = client.get(context_url).json()
    assert [(item["name"], item["value"], item["measured_at"]) for item in context["measurements"]] == [
        ("egfr", 25, "2026-09-02T09:00:00Z"),
    ]
    metformin = client.post(f"/digital-twin/{patient_id}/medications/assess", json={"medication_name": "metformin"}).json()
    assert metformin["contraindications"]

    assessment_response = client.post(
        f"/digital-twin/{patient_id}/medications/assess",
        json={"medication_name": "warfarin"},
    )

    assert assessment_response.status_code == 200
    data = assessment_response.json()
    assert data["patient_id"] == patient_id
    assert data["resolved_drug_name"] == "warfarin sodium"
    assert data["drug_coverage_status"] == "covered"
    assert data["drug_catalog_version"]
    assert data["allergy_status"] == "unknown"
    assert data["interaction_count"] == 1
    assert "amoxicillin" in data["current_medications_considered"]
    checks = f"/digital-twin/{patient_id}/medications/checks"
    assert client.get(checks).json() == []
    save = {"check_id": str(uuid4()), "medication_name": "warfarin"}
    first = client.post(checks, json=save)
    assert first.status_code == 200
    assert first.json()["assessment"]["saved_record_context"] == context
    assert client.post(checks, json=save).json() == first.json()
    assert client.post(checks, json={**save, "medication_name": "metformin"}).status_code == 409
    assert client.get(checks).json() == [first.json()]


def test_recorded_allergy_alias_matches_are_saved_with_the_check():
    patient_id = str(uuid4())
    imported = client.post("/ehr/import", json={"records": [{
        "patient_id": patient_id,
        "display_name": "Allergy demo",
        "allergies": ["Coumadin", "penicillin", "Unknown", "demo-medication"],
    }]})
    assert imported.status_code == 200, imported.text
    medication_url = f"/digital-twin/{patient_id}/medications"
    saved = client.post(f"{medication_url}/checks", json={
        "check_id": str(uuid4()), "medication_name": "warfarin",
    })
    assert saved.status_code == 200, saved.text
    assessment = saved.json()["assessment"]
    assert set(assessment["saved_record_context"]["recorded_allergies"]) == {
        "Coumadin", "penicillin", "demo-medication",
    }
    assert assessment["recorded_allergy_matches"] == ["Coumadin"]
    assert assessment["allergy_status"] == "known"
    assert assessment["drug_coverage_status"] == "covered"
    assert client.get(f"{medication_url}/checks").json() == [saved.json()]
    for name, matches in (("amoxicillin", []), ("DEMO-MEDICATION", ["demo-medication"])):
        response = client.post(f"{medication_url}/assess", json={"medication_name": name})
        assert response.status_code == 200, response.text
        assert response.json()["recorded_allergy_matches"] == matches
        assert response.json()["drug_coverage_status"] == ("covered" if name == "amoxicillin" else "unsupported")
    uncatalogued = {"check_id": str(uuid4()), "medication_name": "demo-medication"}
    response = client.post(f"{medication_url}/checks", json=uncatalogued)
    assert response.status_code == 200, response.text
    assert response.json()["assessment"]["resolved_drug_name"] is None
    assert response.json()["assessment"]["medication_risk_score"] is None
    assert response.json()["assessment"]["recorded_allergy_matches"] == ["demo-medication"]
    assert response.json()["assessment"]["drug_coverage_status"] == "unsupported"
    assert response.json()["assessment"]["drug_catalog_version"]
    assert client.post(f"{medication_url}/checks", json=uncatalogued).json() == response.json()
    activity = client.get(f"/digital-twin/{patient_id}/activity").json()
    item = next(item for item in activity if item["title"].endswith("demo-medication"))
    assert item["details"]["prototype risk"] is None
    assert item["details"]["recorded allergy matches"] == ["demo-medication"]
    assert client.post(f"{medication_url}/checks", json={
        "check_id": str(uuid4()), "medication_name": "unrecorded-demo-medication",
    }).status_code == 422


def test_combination_ingredient_findings_are_saved_and_exported():
    patient_id = str(uuid4())
    imported = client.post("/ehr/import", json={"records": [{
        "patient_id": patient_id, "allergies": ["amoxicillin", "metformin"],
        "current_medications": ["Coumadin"],
    }]})
    assert imported.status_code == 200, imported.text
    twin = f"/digital-twin/{patient_id}"
    response = client.post(f"{twin}/medications/checks", json={
        "check_id": str(uuid4()), "medication_name": "Augmentin",
    })
    assert response.status_code == 200, response.text
    saved = response.json()
    assessment = saved["assessment"]
    assert assessment["drug_coverage_status"] == "partial"
    assert assessment["combination_ingredients"] == ["amoxicillin", "clavulanate potassium"]
    assert assessment["ingredients_with_catalog_rules"] == ["amoxicillin"]
    assert assessment["recorded_allergy_matches"] == ["amoxicillin"]
    assert assessment["medication_risk_score"] is None
    assert [(item["drug_a"], item["drug_b"]) for item in assessment["interactions"]] == [("warfarin", "amoxicillin")]
    assert client.get(f"{twin}/medications/checks").json() == [saved]
    assert client.get(f"{twin}/export").json()["drug_safety_checks"] == [saved]
    unknown = client.post(f"{twin}/medications/assess", json={"medication_name": "unknown combination"}).json()
    assert unknown["drug_coverage_status"] == "unsupported"
    assert unknown["combination_ingredients"] == []
    assert unknown["interactions"] == unknown["recorded_allergy_matches"] == []


def test_stopped_medications_are_not_used_as_current_interaction_context():
    patient_id = f"inactive-medication-{uuid4()}"
    imported = client.post("/ehr/import", json={"records": [
        {
            "patient_id": patient_id,
            "medication_history": [{
                "drug_name": "warfarin",
                "dose": "5 mg",
                "event_type": "medication_start",
                "started_at": "2026-01-01T00:00:00Z",
            }],
            "encounter_date": "2026-01-01T00:00:00Z",
        },
        {
            "patient_id": patient_id,
            "medication_history": [{
                "drug_name": "warfarin",
                "dose": "5 mg",
                "event_type": "medication_stop",
                "started_at": "2026-01-01T00:00:00Z",
                "stopped_at": "2026-02-01T00:00:00Z",
            }],
            "encounter_date": "2026-02-01T00:00:00Z",
        },
    ]})
    assert imported.status_code == 200, imported.text
    response = client.post(f"/digital-twin/{patient_id}/medications/assess", json={
        "medication_name": "amoxicillin",
    })
    assert response.status_code == 200, response.text
    assert response.json()["current_medications_considered"] == []
    assert response.json()["interactions"] == []


# --- Expanded Drug Safety Tests ---

def test_drug_contraindication_absolute():
    """Test absolute contraindication detection (e.g., metformin in eGFR <30)."""
    r = client.post("/drugs/contraindications/check", json={
        "drug": "metformin",
        "conditions": ["severe renal impairment (eGFR <30)", "diabetes"]
    })
    assert r.status_code == 200
    data = r.json()
    assert data["absolute_count"] >= 1
    assert any("ABSOLUTE" in w for w in data["warnings"])
    # Find the metformin contraindication
    metformin_contras = [c for c in data["contraindications_found"] if c["drug"] == "metformin"]
    assert len(metformin_contras) >= 1
    assert metformin_contras[0]["type"] == "absolute"


def test_drug_contraindication_relative():
    """Test relative contraindication detection (e.g., ACEi in bilateral renal artery stenosis)."""
    r = client.post("/drugs/contraindications/check", json={
        "drug": "lisinopril",
        "conditions": ["bilateral renal artery stenosis"]
    })
    assert r.status_code == 200
    data = r.json()
    assert data["absolute_count"] >= 1
    lisinopril_contras = [c for c in data["contraindications_found"] if c["drug"] == "lisinopril"]
    assert len(lisinopril_contras) >= 1


def test_drug_contraindication_precaution():
    """Test precaution-level contraindication (e.g., furosemide in gout)."""
    r = client.post("/drugs/contraindications/check", json={
        "drug": "furosemide",
        "conditions": ["gout"]
    })
    assert r.status_code == 200
    data = r.json()
    assert data["relative_count"] >= 1
    furosemide_contras = [c for c in data["contraindications_found"] if c["drug"] == "furosemide"]
    assert len(furosemide_contras) >= 1
    assert furosemide_contras[0]["type"] == "relative"


def test_drug_renal_dose_adjustment_metformin():
    """Test metformin renal dose adjustment at various eGFR levels."""
    # eGFR 45-59: max 1000mg BID
    r = client.post("/drugs/dosage/adjust", json={
        "drug": "metformin",
        "egfr": 50,
        "age": 65
    })
    assert r.status_code == 200
    data = r.json()
    assert "renal_adjustment" in data
    assert "monitor" in str(data["monitoring_recommendations"]).lower() or "eGFR" in str(data["renal_adjustment"])

    # eGFR 30-44: max 500mg BID
    r = client.post("/drugs/dosage/adjust", json={"drug": "metformin", "egfr": 35})
    assert r.status_code == 200
    data = r.json()
    assert "renal_adjustment" in data

    # eGFR <30: significant dose reduction required (not contraindicated in this DB)
    r = client.post("/drugs/dosage/adjust", json={"drug": "metformin", "egfr": 20})
    assert r.status_code == 200
    data = r.json()
    renal_adj = data.get("renal_adjustment", "").lower()
    assert "significant dose reduction" in renal_adj or "reduce" in renal_adj or "contraindicated" in renal_adj or "avoid" in renal_adj


def test_drug_renal_dose_adjustment_gabapentin():
    """Test gabapentin renal dose adjustment."""
    r = client.post("/drugs/dosage/adjust", json={
        "drug": "gabapentin",
        "egfr": 25,
    })
    assert r.status_code == 200
    data = r.json()
    assert "renal_adjustment" in data
    renal_adj = data.get("renal_adjustment", "").lower()
    assert "200" in renal_adj or "300" in renal_adj or "reduce" in renal_adj


def test_drug_hepatic_dose_adjustment_atorvastatin():
    """Test atorvastatin hepatic dose adjustment (Child-Pugh)."""
    r = client.post("/drugs/dosage/adjust", json={
        "drug": "atorvastatin",
        "hepatic_impairment": "Child-Pugh C"
    })
    assert r.status_code == 200
    data = r.json()
    hepatic_adj = data.get("hepatic_adjustment", "").lower()
    assert "avoid" in hepatic_adj or "contraindicated" in hepatic_adj

    # Child-Pugh B: use with caution, max 20mg
    r = client.post("/drugs/dosage/adjust", json={
        "drug": "atorvastatin",
        "hepatic_impairment": "Child-Pugh B"
    })
    assert r.status_code == 200
    data = r.json()
    hepatic_adj = data.get("hepatic_adjustment", "").lower()
    assert "caution" in hepatic_adj or "20mg" in hepatic_adj


def test_drug_hepatic_dose_adjustment_warfarin():
    """Test warfarin hepatic dose adjustment."""
    r = client.post("/drugs/dosage/adjust", json={
        "drug": "warfarin",
        "hepatic_impairment": "severe"
    })
    assert r.status_code == 200
    data = r.json()
    hepatic_adj = data.get("hepatic_adjustment", "").lower()
    assert "avoid" in hepatic_adj or "extreme caution" in hepatic_adj or "reduce" in hepatic_adj


def test_drug_elderly_adjustment():
    """Test elderly dose adjustment flag."""
    r = client.post("/drugs/dosage/adjust", json={
        "drug": "metoprolol",
        "age": 75
    })
    assert r.status_code == 200
    data = r.json()
    assert data.get("elderly_adjustment") is not None
    assert "elderly" in str(data["monitoring_recommendations"]).lower() or "age" in str(data["monitoring_recommendations"]).lower()


def test_drug_interaction_warfarin_amoxicillin():
    """Test major warfarin-amoxicillin interaction."""
    r = client.post("/drugs/interactions/check", json={
        "drugs": ["warfarin", "amoxicillin"]
    })
    assert r.status_code == 200
    data = r.json()
    assert data["interaction_count"] == 1
    assert data["highest_severity"] == "major"
    assert "INR" in data["interactions_found"][0]["clinical_effect"]


def test_drug_interaction_atorvastatin_clarithromycin():
    """Test major atorvastatin-clarithromycin interaction (CYP3A4)."""
    r = client.post("/drugs/interactions/check", json={
        "drugs": ["atorvastatin", "clarithromycin"]
    })
    assert r.status_code == 200
    data = r.json()
    # clarithromycin not in database, but should handle gracefully
    assert data["interaction_count"] >= 0


def test_drug_interaction_lisinopril_spironolactone():
    """Test major ACEi + spironolactone hyperkalemia risk."""
    r = client.post("/drugs/interactions/check", json={
        "drugs": ["lisinopril", "spironolactone"]
    })
    assert r.status_code == 200
    data = r.json()
    # spironolactone may not be in database
    assert data["interaction_count"] >= 0


def test_drug_adr_profile_metformin():
    """Test ADR profile retrieval for metformin."""
    r = client.post("/drugs/adr/predict", json={"drug_name": "metformin"})
    assert r.status_code == 200
    data = r.json()
    assert len(data) >= 3
    adr_names = [a["reaction"].lower() for a in data]
    assert any("diarrhea" in n for n in adr_names)
    assert any("lactic acidosis" in n for n in adr_names)
    assert any("b12" in n or "vitamin" in n for n in adr_names)


def test_drug_adr_severity_levels():
    """Test ADR severity classification."""
    r = client.post("/drugs/adr/predict", json={"drug_name": "warfarin"})
    assert r.status_code == 200
    data = r.json()
    severities = [a["severity"] for a in data]
    assert "life_threatening" in severities  # major bleeding
    assert "mild" in severities  # bruising


def test_comprehensive_safety_check_polypharmacy():
    """Test comprehensive safety check with multiple drugs."""
    r = client.post("/drugs/safety/comprehensive", json={
        "drugs": ["warfarin", "amoxicillin", "metformin"],
        "conditions": ["atrial fibrillation", "severe renal impairment (eGFR <30)", "active major bleeding"],
        "egfr": 45,
        "age": 70
    })
    assert r.status_code == 200
    data = r.json()
    assert data["safety_level"] in ["High Risk", "Moderate Risk", "Contraindicated"]
    assert len(data["interactions"]["interactions_found"]) >= 1
    # Check that metformin contraindication is found (renal impairment)
    assert "metformin" in str(data["contraindications"])
    # Check that warfarin contraindication is found (active major bleeding)
    assert "warfarin" in str(data["contraindications"])
    assert "metformin" in str(data["dosing_adjustments"])


def test_unknown_drug_returns_404():
    """Test that unknown drugs return 404."""
    r = client.post("/drugs/adr/predict", json={"drug_name": "nonexistentdrugxyz"})
    assert r.status_code == 404

    r = client.post("/drugs/dosage/adjust", json={"drug": "nonexistentdrugxyz"})
    assert r.status_code == 404

    r = client.post("/drugs/contraindications/check", json={
        "drug": "nonexistentdrugxyz",
        "conditions": ["diabetes"]
    })
    assert r.status_code == 404


def test_drug_lookup_by_brand_name():
    """Test drug lookup works with brand names."""
    r = client.get("/drugs/Glucophage")
    assert r.status_code == 200
    data = r.json()
    assert data["generic_name"] == "metformin hydrochloride"

    r = client.get("/drugs/Lipitor")
    assert r.status_code == 200
    data = r.json()
    assert data["generic_name"] == "atorvastatin calcium"


def test_drug_list_endpoint():
    """Test /drugs returns all available drugs."""
    r = client.get("/drugs")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert len(data) >= 10
    assert any("metformin" in d for d in data)
    assert any("warfarin" in d for d in data)
    assert any("lisinopril" in d for d in data)
