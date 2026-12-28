"""Research-only trend projections for selected longitudinal measurements.

These projections are not disease forecasts, causal simulations or treatment predictions.
"""
from datetime import datetime, timedelta, timezone
from math import isfinite
from statistics import median
from .twin_forecast import utc_timestamp

# Exact recorded units only. No implicit conversions or clinical thresholds.
INDICATORS = {
    "glucose": {"diseases": ["diabetes"], "units": ["mg/dL"], "range": [0, 1000], "band_floor": 15},
    "hba1c": {"diseases": ["diabetes"], "units": ["%"], "range": [0, 25], "band_floor": 0.5},
    "blood_pressure_systolic": {"diseases": ["heart-disease"], "units": ["mmHg"], "range": [0, 300], "band_floor": 8},
    "ldl_cholesterol": {"diseases": ["heart-disease"], "units": ["mg/dL"], "range": [0, 500], "band_floor": 10},
    "alt": {"diseases": ["liver-disease"], "units": ["U/L"], "range": [0, 2000], "band_floor": 8},
    "ast": {"diseases": ["liver-disease"], "units": ["U/L"], "range": [0, 2000], "band_floor": 8},
    "bilirubin": {"diseases": ["liver-disease"], "units": ["mg/dL"], "range": [0, 50], "band_floor": 0.3},
    "oxygen_saturation": {"diseases": ["pneumonia"], "units": ["%"], "range": [0, 100], "band_floor": 2},
    "respiratory_rate": {"diseases": ["pneumonia"], "units": ["breaths/min"], "range": [0, 80], "band_floor": 2},
}
# Stroke and sepsis are excluded: extrapolating single measurements would be
# especially misleading for acute, multifactorial clinical events.


def indicator_series(measurements, indicator):
    spec = INDICATORS[indicator]
    low, high = spec["range"]
    series = []
    for item in measurements:
        if getattr(getattr(item, "vital_type", None), "value", None) != indicator:
            continue
        value = getattr(item, "value", None)
        if type(value) not in (int, float) or not low <= value <= high:
            continue
        if not isinstance(getattr(item, "unit", None), str) or item.unit.strip() not in spec["units"]:
            continue
        timestamp = utc_timestamp(getattr(item, "measured_at", None))
        if timestamp is None:
            continue
        series.append((timestamp, float(value)))
    series.sort(key=lambda x: x[0])
    return series


def forecast_indicator(measurements, indicator, *, horizon_days=90, step_days=30, slope_multiplier=1.0):
    if indicator not in INDICATORS:
        raise ValueError("Unsupported indicator")
    if (type(horizon_days) is not int or type(step_days) is not int
            or type(slope_multiplier) not in (int, float)):
        raise ValueError("Invalid projection settings")
    if not 1 <= horizon_days <= 365 or not 1 <= step_days <= 90:
        raise ValueError("Invalid horizon or step")
    if not isfinite(slope_multiplier) or not 0.5 <= slope_multiplier <= 1.5:
        raise ValueError("Invalid sensitivity multiplier")
    spec = INDICATORS[indicator]
    low, high = spec["range"]
    series = indicator_series(measurements, indicator)
    if len(series) > 1000:
        return {"status": "insufficient_data", "reason": "Limit of 1000 observations exceeded", "points": []}
    if len({t.date() for t, _ in series}) != len(series):
        return {"status": "insufficient_data", "reason": "Duplicate observation dates", "points": []}
    if len(series) < 3 or (series[-1][0] - series[0][0]).total_seconds() < 60 * 86400:
        return {"status": "insufficient_data", "reason": "At least three readings over 60 days required", "points": []}
    anchor = series[-1][0]
    if (datetime.max.replace(tzinfo=timezone.utc) - anchor).days < horizon_days:
        return {"status": "insufficient_data", "reason": "Forecast date exceeds supported range", "points": []}
    days = [(t - anchor).total_seconds() / 86400 for t, _ in series]
    slopes = [(series[j][1] - series[i][1]) / (days[j] - days[i])
              for i in range(len(series)) for j in range(i + 1, len(series)) if days[j] > days[i]]
    slope = median(slopes) * slope_multiplier
    intercept = median(v - slope * d for d, (_, v) in zip(days, series))
    residual = median(abs(v - (intercept + slope * d)) for d, (_, v) in zip(days, series))
    offsets = list(range(step_days, horizon_days + 1, step_days))
    if not offsets or offsets[-1] != horizon_days:
        offsets.append(horizon_days)
    points = []
    for offset in offsets:
        raw = intercept + slope * offset
        estimate = max(low, min(high, raw))
        band = max(spec["band_floor"], 2 * residual + abs(slope) * offset * 0.25)
        points.append({
            "date": (anchor + timedelta(days=offset)).date().isoformat(),
            "estimate": round(estimate, 2),
            "clipped": raw != estimate, "illustrative_lower": round(max(low, estimate - band), 2),
            "illustrative_upper": round(min(high, estimate + band), 2),
        })
    return {
        "status": "experimental", "indicator": indicator, "unit": spec["units"][0],
        "associated_research_domains": spec["diseases"], "method": "median_pairwise_slope",
        "observations": len(series), "as_of": anchor.date().isoformat(),
        "slope_per_day": round(slope, 5), "points": points,
        "disclaimer": "Uncalibrated trend extrapolation, not a disease prediction, physiological simulation, clinical confidence interval, or treatment recommendation.",
    }
