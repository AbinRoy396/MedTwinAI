"""Causal ICU features for the public PhysioNet 2019 retrospective research task."""
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO

import numpy as np

MEASUREMENTS = ("HR", "O2Sat", "Temp", "SBP", "MAP", "Resp", "WBC", "Lactate")
STATS = ("current", "last_within_6h", "mean_6h", "current_missing", "hours_since")
FEATURES = ("Age",) + tuple(f"{name}_{stat}" for name in MEASUREMENTS for stat in STATS)
REQUIRED = ("ICULOS", "SepsisLabel", "Age", *MEASUREMENTS)
MAX_HOURS = 48
WINDOW = 6


@dataclass(frozen=True)
class Record:
    patient: str
    site: str
    features: np.ndarray
    target: np.ndarray
    source_rows: int
    source_positive_hours: int
    source_missing: tuple[int, ...]
    payload_digest: str


def parse_record(content, patient, site):
    header = content.splitlines()[0].decode("ascii").split("|") if content else []
    if len(header) != len(set(header)) or not set(REQUIRED).issubset(header):
        raise ValueError("missing_or_duplicate_columns")
    values = np.loadtxt(BytesIO(content), delimiter="|", skiprows=1, ndmin=2)
    if not values.size or values.shape[1] != len(header) or np.isinf(values).any():
        raise ValueError("invalid_or_empty_record")
    columns = {name: values[:, header.index(name)] for name in REQUIRED}
    hours, label = columns["ICULOS"], columns["SepsisLabel"]
    if (not np.isfinite(hours).all() or np.any(hours % 1 != 0) or hours[0] < 1
            or np.any(np.diff(hours) != 1)):
        raise ValueError("invalid_icu_hours")
    if not np.isin(label, [0, 1]).all() or np.any(np.diff(label) < 0):
        raise ValueError("invalid_sepsis_label")
    raw = np.column_stack([columns[name] for name in MEASUREMENTS])
    keep = hours <= MAX_HOURS
    values = raw[keep]
    features = causal_features(values, columns["Age"][keep])
    return Record(patient, site, features, label[keep].astype(np.int8), len(label), int(label.sum()),
                  tuple(np.isnan(raw).sum(axis=0).tolist()), sha256(content).hexdigest())


def causal_features(values, ages):
    output = np.full((len(values), len(FEATURES)), np.nan, dtype=np.float32)
    last = np.full(values.shape[1], -1, dtype=int)
    for i, row in enumerate(values):
        now = np.isfinite(row)
        last[now] = i
        lag = i - last
        available = (last >= 0) & (lag < WINDOW)
        window = values[max(0, i - WINDOW + 1):i + 1]
        counts = np.isfinite(window).sum(axis=0)
        means = np.divide(np.nansum(window, axis=0), counts, out=np.full(row.shape, np.nan), where=counts > 0)
        carried = np.full(row.shape, np.nan)
        carried[available] = values[last[available], np.flatnonzero(available)]
        output[i, 0] = ages[i]
        output[i, 1:] = np.column_stack((row, carried, means, ~now, np.where(available, lag, WINDOW))).ravel()
    return output
