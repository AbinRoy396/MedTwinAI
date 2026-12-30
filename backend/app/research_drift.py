"""Descriptive monitoring of two preselected, compatible binary-model windows."""
from math import isfinite
from statistics import mean


def _number(x):
    return type(x) in (float, int) and isfinite(x)


def _distance(left, right):
    """Two-sample empirical CDF distance, including ties."""
    if not left or not right:
        return None
    a, b = sorted(left), sorted(right)
    i = j = 0
    maximum = 0.
    for value in sorted(set(a + b)):
        while i < len(a) and a[i] <= value:
            i += 1
        while j < len(b) and b[j] <= value:
            j += 1
        maximum = max(maximum, abs(i / len(a) - j / len(b)))
    return maximum


def compare_windows(reference, current, *, features):
    """Rows contain (feature mapping, probability, observed binary outcome or None)."""
    names = tuple(features)
    if not names or any(type(k) is not str or not k.strip() for k in names) or len(set(names)) != len(names):
        raise ValueError("invalid schema")

    def summarize(rows):
        columns = {k: [] for k in names}
        predictions, paired = [], []
        for values, p, y in rows:
            if type(values) is not dict or values.keys() != columns.keys():
                raise ValueError("incompatible features")
            if not _number(p) or not 0 <= p <= 1:
                raise ValueError("invalid probability")
            predictions.append(p)
            if y is not None:
                if type(y) is not int or y not in (0, 1):
                    raise ValueError("invalid outcome")
                paired.append((p, y))
            for k, x in values.items():
                if x is not None:
                    if not _number(x):
                        raise ValueError("invalid measurement")
                    columns[k].append(x)
        if not predictions:
            raise ValueError("empty window")
        report = dict(n=len(predictions), labeled=len(paired), mean_prediction=mean(predictions),
                      prevalence=None, calibration_bias=None, brier=None)
        if paired:
            report.update(prevalence=mean(y for p, y in paired),
                          calibration_bias=mean(p-y for p, y in paired),
                          brier=mean((p-y)**2 for p, y in paired))
        return report, columns, predictions

    a, left, first = summarize(reference)
    b, right, second = summarize(current)
    changes = {}
    for k in names:
        changes[k] = dict(ks=_distance(left[k], right[k]),
                          reference_missing=1-len(left[k])/a["n"],
                          current_missing=1-len(right[k])/b["n"])
    return dict(reference=a, current=b, features=changes, prediction_ks=_distance(first, second),
                research_only=True, diagnostic_approval=False)
