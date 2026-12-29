"""Deterministic research representations for explicitly linked encounter inputs."""

from dataclasses import dataclass
from datetime import datetime
from math import isfinite

import numpy as np

ENCODER_VERSION = "encounter-representation/1"
SHAPES = {"ecg": (12, 1000), "image": (28, 28)}


@dataclass(frozen=True)
class LinkedInput:
    patient: str
    encounter: str
    source: str
    reference: str
    observed: datetime
    available: datetime
    values: object


def encode_encounter(patient, encounter, cutoff, inputs, *, tabular_fields, authorize):
    """Use caller-verified links and positional contracts; return features and masks only."""
    if any(not isinstance(key, str) or not key or key.strip() != key for key in (patient, encounter)):
        raise ValueError("Invalid encounter scope")
    if not isinstance(cutoff, datetime) or cutoff.utcoffset() is None:
        raise ValueError("Invalid encounter cutoff")
    if authorize(patient, encounter) is not True:
        raise PermissionError("Encounter access unavailable")
    if not tabular_fields or len(set(tabular_fields)) != len(tabular_fields):
        raise ValueError("Invalid tabular feature contract")
    shapes = {"tabular": (len(tabular_fields),), "longitudinal": (3,), **SHAPES}
    if set(inputs) - shapes.keys():
        raise ValueError("Unsupported encounter modality")
    features, masks, ages = {}, {}, {}
    for modality, shape in shapes.items():
        item = inputs.get(modality)
        if item is not None:
            if (not isinstance(item, LinkedInput) or (item.patient, item.encounter) != (patient, encounter)
                    or any(not isinstance(key, str) or not key.strip() for key in (item.source, item.reference))):
                raise ValueError("Encounter evidence identity mismatch")
            if any(not isinstance(t, datetime) or t.utcoffset() is None for t in (item.observed, item.available)):
                raise ValueError("Evidence timestamps must specify an offset")
            if item.observed > item.available:
                raise ValueError("Invalid evidence chronology")
        present = item is not None and item.available <= cutoff
        masks[modality] = present
        ages[modality] = (cutoff-item.observed).total_seconds() if present else None
        values = np.zeros(shape) if not present else encode_values(modality, item.values, shape, tabular_fields)
        features[modality] = values.ravel().tolist()
    return {"encoder_version": ENCODER_VERSION, "features": features, "present": masks,
            "age_seconds": ages, "fusion_available": False, "diagnostic_approval": False}


def encode_values(modality, values, shape, fields):
    if modality == "tabular":
        if not isinstance(values, dict) or set(values) != set(fields) or any(
                type(values[key]) not in (int, float) or not isfinite(values[key]) for key in fields):
            raise ValueError("Invalid tabular features")
        values = [values[key] for key in fields]
    vector = np.asarray(values)
    if vector.shape != shape or vector.dtype.kind not in "fiu" or not np.isfinite(vector).all():
        raise ValueError("Invalid representation shape or values")
    vector = vector.astype(np.float64)
    if modality == "image":
        if np.any((vector < 0) | (vector > 255)):
            raise ValueError("Invalid grayscale range")
        return vector/255
    if modality == "ecg":
        scale = np.max(np.abs(vector), axis=1, keepdims=True)
        if np.any(scale == 0):
            raise ValueError("Missing or flat ECG lead")
        normalized = vector/scale
        if np.any(np.ptp(normalized, axis=1) == 0):
            raise ValueError("Flat ECG lead")
        return normalized
    return vector
