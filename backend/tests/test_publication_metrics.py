"""Numerical checks for the publication metrics."""
import numpy as np

from scripts.publication_tabular import measurements, paired_delta, selective_summary


def test_coverage_and_conditional_error():
    truth = np.array([0, 0, 1, 1])
    scores = np.array([.1, .7, .4, .8])
    keep = np.array([True, True, False, False])
    assert selective_summary(truth, scores, keep) == dict(accepted=2, coverage=.5, risk=.5)
    assert selective_summary(truth, scores, ~np.ones(4, dtype=bool))["risk"] is None
    assert paired_delta(truth, scores, scores, np.ones(4, dtype=bool)) == [0, 0]


def test_classification_metrics_against_manual_counts():
    truth = np.array([0, 0, 1, 1])
    scores = np.array([.1, .2, .4, .8])
    result = measurements(truth, scores)
    assert result["confusion"] == [[2, 0], [1, 1]]
    assert result["balanced_accuracy"] == .75
    assert result["sensitivity"] == .5
    assert result["specificity"] == 1
    assert result["auroc"] == result["average_precision"] == 1
    assert np.isclose(result["brier"], .1125)
