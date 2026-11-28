import numpy as np

from digital_twin.pipeline import feature_matrix
from digital_twin.simulation_engine import simulate_trajectory


def test_feature_matrix_has_stable_feature_order_and_defaults():
    snapshot = {'age': 60, 'vitals': [{'heart_rate': 88, 'systolic_bp': 140}]}
    matrix = feature_matrix([snapshot], ['systolic_bp', 'age', 'creatinine', 'heart_rate'])
    assert matrix.tolist() == [[140.0, 60.0, 0.0, 88.0]]


def test_simulation_is_seeded_and_applies_assumed_intervention():
    snapshot = {'vitals': [{'heart_rate': 90.0, 'systolic_bp': 140.0}]}
    first = simulate_trajectory(snapshot, horizon=3, seed=7)
    second = simulate_trajectory(snapshot, horizon=3, seed=7)
    assert first == second
    changed = simulate_trajectory(snapshot, horizon=3, seed=7, interventions={'systolic_bp': -10})
    assert changed[1]['state']['systolic_bp'] == first[1]['state']['systolic_bp'] - 10
    assert all(np.isfinite(point['state']['heart_rate']) for point in first)
