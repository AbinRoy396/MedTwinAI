from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import pytest
from app.research_longitudinal import ReviewedExposure, damped_trend

NOW = datetime(2025, 1, 1, tzinfo=timezone.utc)


def test_invalid_logits_before_saturation():
    torch = pytest.importorskip("torch")
    from ai.research_worker import single_logit_score
    assert single_logit_score(torch.zeros(1,1)) == .5
    for value in [[float("inf")], [float("-inf")], [float("nan")], [1.0, 2.0], [0]]:
        with pytest.raises(ValueError):
            single_logit_score(torch.tensor(value))


def point(day):
    t=NOW+timedelta(days=day)
    return SimpleNamespace(measured_at=t,recorded_at=t,value=95+day/10,
                           vital_type=SimpleNamespace(value="egfr"),unit="mL/min/1.73m2")


def test_no_future_or_stale_trend():
    history=[point(-60),point(-30),point(0)]
    late=point(-1)
    late.recorded_at=NOW+timedelta(days=1)
    forecast=damped_trend(history+[late,point(4)],NOW,30)
    assert forecast==damped_trend(history,NOW,30)
    assert forecast["value"]==pytest.approx(96.8)
    assert forecast["research_only"] and not forecast["diagnostic_approval"]
    assert damped_trend(history,NOW+timedelta(days=1),30) is None
    assert damped_trend(history+[point(0)],NOW,90) is None
    with pytest.raises(ValueError):
        damped_trend(history,NOW,45)
    history[0].value=True
    with pytest.raises(ValueError):
        damped_trend(history,NOW,30)


@pytest.mark.parametrize("endpoint,outcome", [("adr","verified_absent"),("interaction","verified_absent"),
                                              ("response","no_response")])
def test_negative_observation(endpoint,outcome):
    end=NOW+timedelta(days=7)
    row=dict(patient="fixture",encounter="visit",drug="A",dose=1.,unit="test",started=NOW,
             ended=end,assessed=end,followup_end=end,source="fixture",review="review",
             endpoint=endpoint,outcome=outcome)
    if endpoint=="interaction":
        row.update(concomitant="B",concurrent_start=NOW,concurrent_end=end)
    if endpoint=="response":
        row.update(baseline_at=NOW-timedelta(days=1),baseline_reference="before")
    ReviewedExposure(**row)
    for invalid in [dict(assessed=end-timedelta(days=1)),dict(ended=end+timedelta(days=1))]:
        with pytest.raises(ValueError):
            ReviewedExposure(**(row|invalid))
