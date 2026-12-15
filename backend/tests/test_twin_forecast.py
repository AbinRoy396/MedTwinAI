"""Deterministic checks for the experimental eGFR forecast engine."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.twin_forecast import forecast_egfr


def point(day, value, unit="mL/min/1.73m2"):
    return SimpleNamespace(
        vital_type=SimpleNamespace(value="egfr"),
        measured_at=datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(days=day),
        value=value, unit=unit,
    )


def test_declining_trajectory_and_sensitivity():
    data = [point(0, 90), point(45, 85), point(90, 80)]
    baseline = forecast_egfr(data)
    faster = forecast_egfr(data, slope_multiplier=1.5)
    assert baseline["status"] == "experimental"
    assert len(baseline["points"]) == 3
    assert baseline["points"][-1]["estimated_egfr"] < 80
    assert faster["points"][-1]["estimated_egfr"] < baseline["points"][-1]["estimated_egfr"]


def test_insufficient_and_duplicate_observations():
    assert forecast_egfr([point(0, 90), point(90, 80)])["status"] == "insufficient_data"
    assert forecast_egfr([point(0, 90), point(0, 89), point(90, 80)])["status"] == "insufficient_data"


def test_incompatible_unit_is_not_silently_accepted():
    assert forecast_egfr([point(0, 90, "mg/dL"), point(45, 85), point(90, 80)])["status"] == "insufficient_data"


@pytest.mark.parametrize("kwargs", [
    {"horizon_days": 0}, {"step_days": 0}, {"slope_multiplier": 2},
    {"slope_multiplier": float("nan")},
])
def test_rejects_invalid_controls(kwargs):
    with pytest.raises(ValueError):
        forecast_egfr([], **kwargs)


def test_prediction_bands_are_bounded():
    result = forecast_egfr([point(0, 3), point(60, 2), point(120, 1)], horizon_days=365)
    assert all(0 <= p["illustrative_lower"] <= p["estimated_egfr"] <= p["illustrative_upper"] <= 200 for p in result["points"])
