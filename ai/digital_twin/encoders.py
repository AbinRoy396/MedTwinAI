"""Deterministic research representations for explicitly linked encounter inputs."""

from dataclasses import dataclass
from datetime import datetime
from math import isfinite

import numpy as np

ENCODER_VERSION = "encounter-representation/2"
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
    quality: float | None = None


def encode_encounter(patient, encounter, cutoff, inputs, *, tabular_fields, authorize,
                     medication_codes=(), history_codes=()):
    """Use caller-verified links and positional contracts; return features and masks only."""
    if any(not isinstance(key, str) or not key or key.strip() != key for key in (patient, encounter)):
        raise ValueError("Invalid encounter scope")
    if not isinstance(cutoff, datetime) or cutoff.utcoffset() is None:
        raise ValueError("Invalid encounter cutoff")
    if authorize(patient, encounter) is not True:
        raise PermissionError("Encounter access unavailable")
    if not tabular_fields or any(not valid_code_list(codes) for codes in
                                 (tabular_fields, medication_codes, history_codes)):
        raise ValueError("Invalid tabular feature contract")
    shapes = {"tabular": (len(tabular_fields),), "longitudinal": (3,),
              "medication": (len(medication_codes)*5,), "history": (len(history_codes)*2,), **SHAPES}
    if set(inputs) - shapes.keys():
        raise ValueError("Unsupported encounter modality")
    features, masks, feature_masks, ages, quality, provenance = {}, {}, {}, {}, {}, {}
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
            if item.quality is not None and (type(item.quality) not in (int, float)
                                              or not isfinite(item.quality)
                                              or not 0 <= item.quality <= 1):
                raise ValueError("Invalid quality score")
        present = item is not None and item.available <= cutoff
        masks[modality] = present
        ages[modality] = (cutoff-item.observed).total_seconds() if present else None
        quality[modality] = item.quality if present else None
        provenance[modality] = ({"source": item.source, "reference": item.reference,
                                 "observed": item.observed.isoformat(),
                                 "available": item.available.isoformat()} if present else None)
        if present:
            values, valid = encode_values(modality, item.values, shape, tabular_fields,
                                          medication_codes, history_codes, cutoff)
        else:
            values, valid = np.zeros(shape), np.zeros(shape, dtype=bool)
        features[modality] = values.ravel().tolist()
        feature_masks[modality] = valid.ravel().tolist()
    return {"encoder_version": ENCODER_VERSION, "features": features, "present": masks,
            "feature_present": feature_masks, "age_seconds": ages, "quality": quality,
            "provenance": provenance, "fusion_available": False, "diagnostic_approval": False}


def valid_code_list(codes):
    return (isinstance(codes, (tuple, list))
            and all(type(code) is str and code and code.strip() == code for code in codes)
            and len(set(codes)) == len(codes))


def aware(value):
    return isinstance(value, datetime) and value.utcoffset() is not None


def encode_values(modality, values, shape, fields, medication_codes=(), history_codes=(), cutoff=None):
    if modality == "tabular":
        if not isinstance(values, dict) or set(values) != set(fields) or any(
                v is not None and (type(v) not in (int, float) or not isfinite(v))
                for v in values.values()):
            raise ValueError("Invalid tabular features")
        valid = np.array([values[key] is not None for key in fields], dtype=bool)
        values = [values[key] if values[key] is not None else 0.0 for key in fields]
    elif modality == "medication":
        if (not medication_codes or not isinstance(values, dict)
                or set(values) - set(medication_codes)):
            raise ValueError("Invalid medication contract")
        features, valid = [], []
        for code in medication_codes:
            entry = values.get(code)
            if entry is None:
                features.extend([0.] * 5)
                valid.extend([False] * 5)
                continue
            if (not isinstance(entry, dict)
                    or set(entry) != {"dose_mg", "route", "started", "stopped"}
                    or type(entry["dose_mg"]) not in (int, float)
                    or not isfinite(entry["dose_mg"])
                    or not 0 < entry["dose_mg"] <= 10000
                    or entry["route"] not in ("oral", "iv")
                    or not aware(entry["started"])
                    or (entry["stopped"] is not None and not aware(entry["stopped"]))
                    or entry["started"] > cutoff
                    or (entry["stopped"] is not None
                        and not entry["started"] <= entry["stopped"] <= cutoff)):
                raise ValueError("Invalid medication exposure")
            active = entry["stopped"] is None or cutoff < entry["stopped"]
            features.extend([1., float(active), float(entry["dose_mg"]),
                             float(entry["route"] == "oral"),
                             (cutoff - entry["started"]).total_seconds()/86400])
            valid.extend([True] * 5)
        values = features
    elif modality == "history":
        if (not history_codes or not isinstance(values, dict)
                or set(values) - set(history_codes)):
            raise ValueError("Invalid history contract")
        features, valid = [], []
        for code in history_codes:
            onset = values.get(code)
            if onset is None:
                features.extend([0., 0.])
                valid.extend([False, False])
                continue
            if not aware(onset) or onset > cutoff:
                raise ValueError("Invalid documented history onset")
            features.extend([1., (cutoff-onset).total_seconds()/86400])
            valid.extend([True, True])
        values = features
    else:
        valid = np.ones(shape, dtype=bool)
    vector = np.asarray(values)
    valid = np.asarray(valid, dtype=bool)
    if vector.shape != shape or vector.dtype.kind not in "fiu" or not np.isfinite(vector).all():
        raise ValueError("Invalid representation shape or values")
    vector = vector.astype(np.float64)
    if modality == "image":
        if np.any((vector < 0) | (vector > 255)):
            raise ValueError("Invalid grayscale range")
        return vector/255, valid
    if modality == "ecg":
        scale = np.max(np.abs(vector), axis=1, keepdims=True)
        if np.any(scale == 0):
            raise ValueError("Missing or flat ECG lead")
        normalized = vector/scale
        if np.any(np.ptp(normalized, axis=1) == 0):
            raise ValueError("Flat ECG lead")
        return normalized, valid
    return vector, valid
