"""Rolling-origin software checks on deterministic fictional records."""
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from math import sin, sqrt
from statistics import mean

import numpy as np

from ai.digital_twin.models import VitalSign, VitalType
from app.twin_multidisease import INDICATORS
from app.twin_simulation import Settings, simulate

START = datetime(2024, 1, 1, tzinfo=timezone.utc)


def records(key: str, profile: int) -> dict[int, VitalSign]:
    spec = INDICATORS.get(key, {"units": ["mL/min/1.73m2"], "range": [0, 200]})
    points = {}
    for i in range(16):
        if (profile + 3*i) % 17 == 0:
            continue
        # Mixed linear, periodic and reversing trajectories in arbitrary instrument ranges.
        value = spec["range"][1] * (.25 + .02*profile + .002*(profile%5-2)*i +
                                   .018*sin(i+profile) + .004*(i-8 if i>8 else 0))
        t = START + timedelta(days=30*i)
        points[i] = VitalSign(VitalType(key), round(value, 3), spec["units"][0], t, recorded_at=t)
    return points


def evaluate() -> str:
    lines = ["| Indicator | Days | N | Forecast MAE | Forecast RMSE | Forecast bias | LOCF MAE | LOCF RMSE | LOCF bias | Mean MAE | Mean RMSE | Mean bias | Trend MAE | Trend RMSE | Trend bias | Illustrative band coverage |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    total = missing = 0
    for key in ["egfr", *INDICATORS]:
        errors = defaultdict(list)
        for profile in range(12):
            rows = records(key, profile)
            total += 16
            missing += 16-len(rows)
            for i in range(3, 13):
                if i not in rows:
                    continue
                cutoff = rows[i].measured_at + timedelta(seconds=1)
                past = [r for r in rows.values() if r.measured_at < cutoff and r.recorded_at < cutoff]
                result = simulate(past, Settings(indicator=key))
                assert result.status == "experimental"
                for j in (1, 3):
                    if i+j not in rows:
                        continue
                    point = result.baseline.points[j-1]
                    target = rows[i+j]
                    assert point.date == target.measured_at.date() and target.measured_at >= cutoff
                    history = sorted((key, row.value) for key, row in rows.items()
                                     if row.measured_at < cutoff and row.recorded_at < cutoff)
                    trend_prediction = float(np.polyval(np.polyfit([k for k, _ in history],
                                                                    [v for _, v in history], 1), i+j))
                    errors[j*30].append((point.estimate-target.value, past[-1].value-target.value,
                                         mean(v for _, v in history)-target.value,
                                         trend_prediction-target.value,
                                         point.illustrative_lower <= target.value <= point.illustrative_upper))
        for days, values in sorted(errors.items()):
            forecast, locf, historical_mean, trend, coverage = zip(*values)
            stats = [v for sample in (forecast, locf, historical_mean, trend) for v in (
                mean(map(abs, sample)), sqrt(mean(e*e for e in sample)), mean(sample))]
            lines.append(f"| {key} | {days} | {len(values)} | " +
                         " | ".join(f"{v:.3f}" for v in stats) + f" | {mean(coverage):.1%} |")
    return f"Missing observations {missing}/{total} ({missing/total:.2%}).\n\n" + "\n".join(lines)


if __name__ == "__main__":
    print(evaluate())
