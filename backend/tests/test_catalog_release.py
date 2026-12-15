"""Frozen US label identity checks. Changes require deliberate source reconciliation."""
import pytest

from app.medication_reference import CATALOG, identify
from app.safety_chart import Course
from app.safety_rules import resolve


PINS = {
    "metformin": ("ed6e6f87-ddd7-4c9d-a263-47154d3a9478", 103, "immediate-release tablet",
        "500 850 1000", None),
    "lisinopril": ("838c2d78-d2d8-4981-9ec9-e50ef9e1a5d8", 2, "tablet",
        "2.5 5 10 20 30 40", "Zestril"),
    "losartan": ("9949448f-c3b9-44ee-94ed-c1aca8c90f39", 9, "film-coated tablet",
        "25 50 100", "Cozaar"),
    "amlodipine": ("abd6a2ca-40c2-485c-bc53-db1c652505ed", 29, "tablet",
        "2.5 5 10", "Norvasc"),
    "atorvastatin": ("a60cc18b-0631-4cf0-b021-9f52224ece65", 8, "film-coated tablet",
        "10 20 40 80", "Lipitor"),
    "spironolactone": ("0fed2822-3a03-4b64-9857-c682fcd462bc", 26, "film-coated tablet",
        "25 50 100", "Aldactone"),
    "empagliflozin": ("faf3dd6a-9cd0-39c2-0d2e-232cb3f67565", 32, "film-coated tablet",
        "10 25", "Jardiance"),
    "dapagliflozin": ("72ad22ae-efe6-4cd6-a302-98aaee423d69", 49, "film-coated tablet",
        "5 10", "Farxiga"),
    "furosemide": ("2c9b4d8f-0770-482d-a9e6-9c616a440b1a", 7, "tablet",
        "20 40 80", "Lasix"),
    "glimepiride": ("657f1b51-2f82-44f6-a23d-97f4b34b3c45", 22, "tablet",
        "1 2 4", None),
}


@pytest.mark.parametrize("key", PINS)
def test_release_label(key):
    assert set(CATALOG) == set(PINS)
    uid, version, form, strengths, brand = PINS[key]
    item = CATALOG[key]
    assert item.jurisdiction == "US" and item.version == version
    assert item.source == f"https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid={uid}"
    assert item.brand_name == brand and identify(brand or item.generic_name) == key
    assert item.strength == tuple(mg + " mg" for mg in strengths.split())
    for strength in item.strength:
        course = Course(recorded_name=item.generic_name, formulation=form, route="oral", strength=strength)
        assert resolve(course) == uid
        for field in ("strength", "formulation", "route"):
            assert resolve(course.model_copy(update={field: "unknown"})) is None
