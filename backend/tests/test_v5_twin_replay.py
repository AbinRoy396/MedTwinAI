from datetime import datetime, timedelta, timezone

import pytest
from app.twin_replay import Revision, replay, Settings, VitalType
from app.twin_multidisease import INDICATORS
from app.twin_simulation import Result

NOW = datetime(2025, 6, 1, tzinfo=timezone.utc)


def data(key="egfr"):
    unit = "ml/min/1.73m2" if key == "egfr" else INDICATORS[key]["units"][0]
    return [Revision(patient="p", encounter="e", source="fixture", reference=str(i),
                     measured=NOW-timedelta(days=90-30*i), recorded=NOW,
                     indicator=VitalType(key), unit=unit, value=10+i) for i in range(4)]


def run(rows, day=0, key="egfr"):
    return replay("p", "e", NOW+timedelta(days=day),
                  Settings(indicator=key, slope_multiplier=1.5, horizon_days=120),
                  authorize=lambda *_: True, load=lambda *_: rows)


@pytest.mark.parametrize("key", ["egfr", *INDICATORS])
def test_sensitivity(key):
    rows = data(key)
    r = run(rows, key=key)
    base = r.evidence.personal_baseline
    assert base.prior_median == base.prior_mean == 11 and base.prior_sd == 1
    assert base.latest_change == 2 and base.previous_gap_days == 30
    assert r.explanation.differences[-1] == r.difference
    assert r.explanation.beyond_history == [False, False, False, True]
    assert r.explanation.compared_days == [30, 60, 90, 120]
    assert r.explanation.causal is False and not r.explanation.calibrated
    assert r == run(reversed(rows), key=key)
    assert Result.model_validate_json(r.model_dump_json()) == r
    assert Result.model_validate(r.model_dump(exclude={"explanation"})).explanation is None


def test_delayed_revision_and_withdrawal():
    rows = data()
    changes = [Revision(**{**rows[-1].model_dump(), "value": v, "recorded": NOW+timedelta(days=i)})
               for i, v in [(1, 180), (2, None)]]
    stream = rows + changes + rows
    assert run(stream) == run(rows)
    assert run(reversed(stream), 1).history[-1].value == 180
    assert len(run(stream, 2).history) == 3
    assert run([], 2).explanation.missing_evidence
    assert run(rows[:2]).explanation.differences == []


def test_ambiguous_and_unauthorized():
    rows = data()
    with pytest.raises(PermissionError):
        replay("p", "e", NOW, Settings(indicator="egfr"), authorize=lambda *_: False,
               load=lambda *_: pytest.fail("premature read"))
    for update in ({"patient": "other"}, {"encounter": "other"}, {"value": 91}):
        with pytest.raises(ValueError):
            run(rows + [Revision(**{**rows[0].model_dump(), **update})])


def test_clipped_and_bad_dates():
    rows = data("oxygen_saturation")
    high = [Revision(**{**r.model_dump(), "value": 60+12*i}) for i, r in enumerate(rows)]
    assert run(high, key="oxygen_saturation").alternative.points[-1].clipped
    for update in ({"value": True}, {"value": float("inf")}, {"source": " "},
                   {"recorded": NOW-timedelta(days=120)}, {"measured": NOW.replace(tzinfo=None)}):
        with pytest.raises(ValueError):
            Revision(**{**rows[0].model_dump(), **update})
