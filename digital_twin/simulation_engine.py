"""Exploratory, reproducible trajectory simulation for research demonstrations.

It is a bounded mean-reversion baseline, not a learned causal model.
Intervention changes are explicit assumptions and never treatment advice.
"""
from __future__ import annotations

import copy
import numpy as np

NORMALS = {"heart_rate": 75.0, "systolic_bp": 120.0, "diastolic_bp": 80.0, "respiratory_rate": 16.0, "spo2": 98.0}
BOUNDS = {"heart_rate": (20.0, 240.0), "systolic_bp": (50.0, 300.0), "diastolic_bp": (30.0, 200.0), "respiratory_rate": (4.0, 80.0), "spo2": (50.0, 100.0)}


def simulate_trajectory(patient_snapshot, horizon=12, dt_hours=1.0, interventions=None, seed=42, samples=1):
    """Return one trajectory or a stochastic sample bundle.

    `interventions` is a mapping of vital names to assumed additive changes, or
    a list of `{at_step, changes}` mappings.
    """
    if horizon < 1 or samples < 1:
        raise ValueError("horizon and samples must be positive")
    vitals = patient_snapshot.get("vitals", [])
    last = vitals[-1].copy() if vitals else {**NORMALS}
    events = interventions if isinstance(interventions, list) else [{"at_step": 1, "changes": interventions or {}}]
    rng = np.random.default_rng(seed)
    trajectories = [_single_trajectory(last, horizon, dt_hours, events, rng) for _ in range(samples)]
    if samples == 1:
        return trajectories[0]
    return {"trajectories": trajectories, "methodology": "research-only stochastic mean-reversion baseline; interventions are assumed, not causal effects"}


def _single_trajectory(last, horizon, dt_hours, events, rng):
    current = copy.deepcopy(last)
    trajectory = [{"t": 0, "state": current.copy()}]
    for step in range(1, horizon + 1):
        for key, value in list(current.items()):
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                continue
            drift = 0.05 * (NORMALS.get(key, value) - value)
            result = float(value + drift + rng.normal(0.0, 0.02 * max(1.0, abs(value))))
            current[key] = float(np.clip(result, *BOUNDS[key])) if key in BOUNDS else result
        for event in events:
            if event and event.get("at_step", 1) == step:
                for key, change in (event.get("changes") or {}).items():
                    if key in current and isinstance(change, (int, float)) and not isinstance(change, bool):
                        current[key] = float(current[key] + change)
        trajectory.append({"t": step * dt_hours, "state": current.copy()})
    return trajectory
