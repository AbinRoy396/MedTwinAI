"""Research-only indicator forecasting tests; not clinical validation."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from app.twin_multidisease import INDICATORS, forecast_indicator


def reading(indicator, day, value, unit):
    return SimpleNamespace(
        vital_type=SimpleNamespace(value=indicator), value=value, unit=unit,
        measured_at=datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(days=day),
    )


@pytest.mark.parametrize("indicator", list(INDICATORS))
def test_supported_indicators(indicator):
    spec = INDICATORS[indicator]
    unit = spec["units"][0]
    data = [reading(indicator, day, value, unit) for day, value in [(0, 10), (45, 11), (90, 12)]]
    result = forecast_indicator(data, indicator)
    assert result["status"] == "experimental"
    assert result["indicator"] == indicator
    assert len(result["points"]) == 3
    assert all(p["illustrative_lower"] <= p["estimate"] <= p["illustrative_upper"] for p in result["points"])


def test_no_implicit_unit_conversion():
    values = [reading("glucose", day, 6, "mmol/L") for day in (0, 45, 90)]
    assert forecast_indicator(values, "glucose")["status"] == "insufficient_data"


def test_duplicate_dates_rejected():
    data = [reading("hba1c", d, v, "%") for d, v in [(0, 5), (0, 6), (90, 7)]]
    assert forecast_indicator(data, "hba1c")["status"] == "insufficient_data"


def test_missing_history_rejected():
    assert forecast_indicator([], "alt")["status"] == "insufficient_data"


@pytest.mark.parametrize("indicator", ["stroke", "sepsis", "egfr", "unknown"])
def test_unsupported_indicator_rejected(indicator):
    with pytest.raises(ValueError):
        forecast_indicator([], indicator)


def test_invalid_sensitivity_rejected():
    with pytest.raises(ValueError):
        forecast_indicator([], "glucose", slope_multiplier=float("nan"))


def test_projection_is_bounded():
    data = [reading("oxygen_saturation", d, v, "%") for d, v in [(0, 98), (45, 99), (90, 100)]]
    result = forecast_indicator(data, "oxygen_saturation", horizon_days=365)
    assert all(0 <= p["illustrative_lower"] <= p["estimate"] <= p["illustrative_upper"] <= 100 for p in result["points"])
