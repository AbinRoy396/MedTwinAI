from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
import pytest
from app.twin_forecast import forecast_egfr, egfr_series
from app.twin_multidisease import forecast_indicator, indicator_series


@pytest.mark.parametrize("key,unit,series,forecast", [
    ("egfr", "ml/min/1.73m2", egfr_series, forecast_egfr),
    ("glucose", "mg/dL", lambda rows: indicator_series(rows, "glucose"),
     lambda rows: forecast_indicator(rows, "glucose")),
])
def test_unrepresentable_utc_and_forecast_horizon(key, unit, series, forecast):
    def row(date):
        return SimpleNamespace(vital_type=SimpleNamespace(value=key), unit=unit,
                               value=90., measured_at=date)
    extreme = datetime.min.replace(tzinfo=timezone(timedelta(hours=1)))
    assert not series([row(extreme)])
    anchor = datetime.max.replace(tzinfo=timezone.utc)
    points = [row(anchor-timedelta(days=d)) for d in (90, 60, 0)]
    result = forecast(points)
    assert result["status"] == "insufficient_data" and result["points"] == []


def test_simulation_excludes_unrepresentable_utc():
    from ai.digital_twin.models import VitalSign, VitalType
    from app.twin_simulation import simulate, Settings
    extreme = datetime.min.replace(tzinfo=timezone(timedelta(hours=1)))
    row = VitalSign(VitalType.GLUCOSE, 90., "mg/dL", extreme, recorded_at=extreme)
    result = simulate([row], Settings(indicator="glucose"), cutoff=datetime.now(timezone.utc))
    assert result.status == "insufficient_data"
    assert result.evidence.unavailable_at_cutoff == 1
