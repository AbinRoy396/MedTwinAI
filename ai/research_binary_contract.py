"""Fail closed on ambiguous binary checkpoint metadata before prediction."""
from numbers import Real
import math


def checked_threshold(classes, threshold):
    labels = tuple(classes)
    if len(labels) != 2 or any(isinstance(x, bool) or not isinstance(x, Real) or x != i
                               for i, x in enumerate(labels)):
        raise ValueError("checkpoint_contract_mismatch")
    if isinstance(threshold, bool) or not isinstance(threshold, Real) or not 0 <= threshold <= 1:
        raise ValueError("invalid_model_threshold")
    return float(threshold)


def binary_score(scores):
    """Validate one complete binary distribution in fitted class order."""
    import numpy as np

    values = np.asarray(scores)
    if (values.shape != (1, 2) or values.dtype.kind not in "fiu"
            or not np.all((values >= 0) & (values <= 1))
            or not math.isclose(float(values.sum()), 1., abs_tol=1e-6)):
        raise ValueError("invalid_model_output")
    return float(values[0, 1])
