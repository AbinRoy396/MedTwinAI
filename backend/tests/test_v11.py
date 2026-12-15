from datetime import date

import pytest

from app.medication_expansion import PAIRS
from app.medication_reference import CATALOG, identify
from app.safety_chart import Course, Symptom
from app.safety_fixtures import fixture
from app.safety_rules import evaluate, resolve
from scripts.evaluate_renal_review import EXPECTED


def kinds(chart):
    return {a.alert_type for a in evaluate(chart)}


@pytest.mark.parametrize("name,expected", EXPECTED.items())
def test_selected_families(name, expected):
    assert kinds(fixture(name)) & set.union(*EXPECTED.values()) == expected


@pytest.mark.parametrize("key", PAIRS)
def test_labels_and_allergy(key):
    item = CATALOG[key]
    assert identify(item.brand_name or item.generic_name) == key
    assert identify(key + " XR") is None
    assert item.source.endswith(str(item.drug_id)) and item.published <= item.retrieved
    assert item.version and item.monitoring and item.renal_precautions and item.hepatic_precautions
    assert item.dose_reference and item.interaction_references and not item.reviewed_at
    chart = fixture("stable")
    med = Course(recorded_name=key, strength=item.strength[0], route="oral", formulation=item.formulation)
    assert resolve(med) and not resolve(med.model_copy(update={"route": "unknown"}))
    chart.medications = [med]
    chart.allergies = [item.generic_name]
    assert "allergy" in kinds(chart)


@pytest.mark.parametrize("key,other", [(k, p) for k in PAIRS for p in PAIRS[k]])
def test_both_orders(key, other):
    chart = fixture("stable")
    chart.medications = [Course(recorded_name=k) for k in (key, other)]
    for _ in range(2):
        found = [a for a in evaluate(chart) if a.alert_type in {"interaction", "contraindication"}]
        assert len(found) == 1 and CATALOG[key].source in found[0].evidence
        assert "interaction_unknown" not in kinds(chart)
        chart.medications.reverse()


def test_separate_exposures_and_boundary():
    chart = fixture("stenosis")
    chart.medications.append(chart.medications[0].model_copy(update={
        "started": date(2025, 1, 1), "stopped": date(2025, 2, 1)}))
    chart.symptoms = [Symptom(symptom="edema", onset_day="2026-01-01")]
    assert "possible_event" in kinds(chart)
    chart.symptoms[0].onset_day = chart.medications[0].started
    assert "insufficient_evidence" in kinds(chart)


def test_ckd_context_and_quality():
    chart = fixture("albuminuria")
    chart.conditions = []
    assert "albuminuria_change" not in kinds(chart)
    chart.conditions = ["ckd"]
    p = next(p for p in chart.observations if p.code == "uacr")
    p.value = 41
    assert "albuminuria_change" not in kinds(chart)
    p.value = 40
    p.quality = "unverified"
    assert "albuminuria_change" not in kinds(chart)
