"""Fail closed on ambiguous binary checkpoint metadata before prediction."""
from numbers import Real


def checked_threshold(classes, threshold):
    labels = tuple(classes)
    if len(labels) != 2 or any(isinstance(x, bool) or not isinstance(x, Real) or x != i
                               for i, x in enumerate(labels)):
        raise ValueError("checkpoint_contract_mismatch")
    if isinstance(threshold, bool) or not isinstance(threshold, Real) or not 0 <= threshold <= 1:
        raise ValueError("invalid_model_threshold")
    return float(threshold)
