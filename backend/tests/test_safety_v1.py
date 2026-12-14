from datetime import date

import pytest

from app.medication_reference import CATALOG, UNAVAILABLE, identify, label_reference
from app.safety_chart import Course, Symptom
from app.safety_fixtures import fixture
from app.safety_rules import evaluate, resolve


@pytest.mark.parametrize("name,key,version", [
    (" COZAAR ", "losartan", 9), ("Zestril", "lisinopril", 2),
    ("metformin hydrochloride", "metformin", 103),
])
def test_reference(name, key, version):
    assert identify(name) == key and identify(name+" plus") is None
    drug = CATALOG[key]
    assert label_reference(drug.drug_id) == drug
    assert drug.version == version and drug.retrieved >= drug.published
    assert drug.source.endswith(str(drug.drug_id))
    assert drug.monitoring and drug.dose_reference and drug.renal_precautions
    assert drug.reviewed_at is None


def test_pair_and_coverage():
    chart = fixture("dual")
    assert all(resolve(m) for m in chart.medications)
    interaction = next(a for a in evaluate(chart) if a.alert_type == "interaction")
    assert "7.4" in interaction.evidence and "duplication" in interaction.review_action
    assert "contraindication" in {a.alert_type for a in evaluate(fixture("angioedema"))}
    assert any(a.alert_type == "interaction_unknown" and a.explanation == UNAVAILABLE
               for a in evaluate(fixture("unknown")))


def test_multiple_explanations_and_stopped_course():
    events = [a for a in evaluate(fixture("ambiguous")) if a.alert_type == "possible_event"]
    assert len(events) == 2 and all("Other documented match" in str(a.patient_factors) for a in events)
    assert "alternative_explanation" in {a.alert_type for a in evaluate(fixture("postcourse"))}


def test_organ_specific_gates():
    assert "hepatic_warning" in {a.alert_type for a in evaluate(fixture("hepatic"))}
    assert "cardiovascular_precaution" in {a.alert_type for a in evaluate(fixture("cardiac"))}
    renal = next(a for a in evaluate(fixture("declining")) if a.alert_type == "renal_review")
    assert "uacr" in renal.missing_information
    assert not any(a.alert_type == "ckd_change" for a in evaluate(fixture("declining")))
    chart = fixture("ckd")
    assert {"ckd_change", "renal_precaution"} <= {a.alert_type for a in evaluate(chart)}
    chart.observations[1].value = 52
    assert not any(a.alert_type == "ckd_change" for a in evaluate(chart))
    chart.observations[1].quality = "conflicting"
    assert not any(a.alert_type == "renal_precaution" for a in evaluate(chart))
