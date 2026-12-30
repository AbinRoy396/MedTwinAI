"""Experimental, non-clinical longitudinal eGFR extrapolation.

No treatment effects are modeled. Bands are heuristic, not calibrated prediction intervals.
"""
from datetime import datetime, timedelta, timezone
from math import isfinite
from statistics import median


def utc_timestamp(timestamp):
    if not isinstance(timestamp, datetime):
        return None
    try:
        return timestamp.astimezone(timezone.utc) if timestamp.utcoffset() is not None else None
    except (OverflowError, ValueError):
        return None

def egfr_series(measurements):
    series = []
    for point in measurements:
        kind = getattr(getattr(point, "vital_type", None), "value", None)
        value = getattr(point, "value", None)
        if kind != "egfr" or type(value) not in (int, float) or not 0 <= value <= 200:
            continue
        if not isinstance(getattr(point, "unit", None), str) or point.unit.strip().lower().replace(" ", "") not in {
            "ml/min/1.73m2", "ml/min/1.73m²"
        }:
            continue
        timestamp = utc_timestamp(getattr(point, "measured_at", None))
        if timestamp is None:
            continue
        series.append((timestamp, float(value)))
    series.sort(key=lambda p: p[0])
    return series


def forecast_egfr(measurements, *, horizon_days=90, step_days=30, slope_multiplier=1.0):
    if (type(horizon_days) is not int or type(step_days) is not int
            or type(slope_multiplier) not in (int, float)):
        raise ValueError("Invalid projection settings")
    if not 1 <= horizon_days <= 365 or not 1 <= step_days <= 90:
        raise ValueError("Invalid forecast horizon or step")
    if not 0.5 <= slope_multiplier <= 1.5 or not isfinite(slope_multiplier):
        raise ValueError("Invalid sensitivity multiplier")
    series = egfr_series(measurements)
    if len(series) > 1000:
        return {"status": "insufficient_data", "reason": "Limit of 1000 observations exceeded", "points": []}
    # Repeated same-day values are ambiguous; do not silently select a winner.
    if len({t.date() for t, _ in series}) != len(series):
        return {"status": "insufficient_data", "reason": "Duplicate measurement dates", "points": []}
    if len(series) < 3 or (series[-1][0] - series[0][0]).days < 60:
        return {"status": "insufficient_data", "reason": "At least three observations spanning 60 days required", "points": []}
    anchor = series[-1][0]
    if (datetime.max.replace(tzinfo=timezone.utc) - anchor).days < horizon_days:
        return {"status": "insufficient_data", "reason": "Forecast date exceeds supported range", "points": []}
    days = [(t - anchor).total_seconds() / 86400 for t, _ in series]
    slopes = [(series[j][1] - series[i][1]) / (days[j] - days[i])
              for i in range(len(series)) for j in range(i + 1, len(series))
              if days[j] > days[i]]
    if not slopes:
        return {"status": "insufficient_data", "reason": "No distinct observation times", "points": []}
    slope = median(slopes) * slope_multiplier
    intercept = median([v - slope * d for d, (_, v) in zip(days, series)])
    residual = median([abs(v - (intercept + slope * d)) for d, (_, v) in zip(days, series)])
    # This is an illustrative residual band, not a statistically validated CI.
    points = []
    for d in list(range(step_days, horizon_days + 1, step_days)) + ([horizon_days] if horizon_days % step_days else []):
        raw = intercept + slope * d
        estimate = max(0.0, min(200.0, raw))
        spread = max(5.0, 2 * residual + abs(slope) * d * 0.25)
        points.append({"date": (anchor + timedelta(days=d)).date().isoformat(),
                       "estimated_egfr": round(estimate, 2),
                       "clipped": raw != estimate, "illustrative_lower": round(max(0.0, estimate - spread), 2),
                       "illustrative_upper": round(min(200.0, estimate + spread), 2)})
    return {"status": "experimental", "method": "median_pairwise_slope",
            "observations": len(series), "as_of": anchor.date().isoformat(),
            "slope_per_day": round(slope, 5), "points": points,
            "disclaimer": "Synthetic/research extrapolation only. Not a clinical prediction, calibrated interval, or treatment recommendation."}
