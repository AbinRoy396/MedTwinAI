"""Small author-defined software oracle. No independent clinical labels."""
from collections import Counter
from time import perf_counter

from app.safety_fixtures import SCENARIOS, fixture
from app.safety_rules import evaluate

# Evaluate only these finding families. Data quality and descriptive trends have separate tests.
EXPECTED = {
    "potassium_pair": {"interaction"},
    "class_overlap": {"therapeutic_duplication", "interaction_unknown"},
    "liver_change": {"hepatic_warning"},
    "stenosis": {"cardiovascular_precaution"},
    "anuria": {"contraindication"},
    "unknown_start": {"unknown_exposure", "insufficient_evidence"},
    "albuminuria": {"albuminuria_change"},
    "brand_overlap": {"duplicate_ingredient"},
    "volume": {"interaction"},
    "stable": set(),
    "declining": {"renal_review", "possible_event"},
    "allergy": {"allergy"},
    "interaction": {"interaction"},
    "symptom": {"possible_event"},
    "duplicate": {"duplicate_ingredient"},
    "missing": set(),
    "conflict": {"conflicting_courses"},
    "liver": {"hepatic_precaution"},
    "review": {"renal_review"},
    "unknown": {"interaction_unknown"},
    "dual": {"interaction"},
    "angioedema": {"contraindication"},
    "hepatic": {"hepatic_warning"},
    "cardiac": {"cardiovascular_precaution"},
    "postcourse": {"alternative_explanation"},
    "ambiguous": {"interaction", "possible_event"},
    "ckd": {"ckd_change", "renal_precaution"},
    "stale": set(),
    "urgent": {"urgent_assessment"},
}


def run():
    assert set(EXPECTED) == set(SCENARIOS)
    labels = set.union(*EXPECTED.values())
    counts = Counter()
    start = perf_counter()
    for name, expected in EXPECTED.items():
        actual = {a.alert_type for a in evaluate(fixture(name))} & labels
        counts.update(tp=len(actual & expected), fp=len(actual - expected),
                      fn=len(expected - actual), tn=len(labels - (expected | actual)))
    print("Synthetic scenario checks", len(EXPECTED), "families", len(labels), dict(counts))
    print("Fixture and evaluation time (ms)", round((perf_counter()-start)*1000, 2))
    return counts


if __name__ == "__main__":
    results = run()
    raise SystemExit(int(bool(results["fp"] or results["fn"])))
