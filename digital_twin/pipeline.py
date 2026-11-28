"""Shared feature extraction and inference helpers for the twin baseline."""
from __future__ import annotations

from typing import Any, Mapping, Sequence

import numpy as np


DEFAULT_FEATURES = (
    "age", "heart_rate", "systolic_bp", "diastolic_bp",
    "respiratory_rate", "spo2", "sodium", "potassium", "creatinine",
    "hemoglobin",
)


def latest_measurements(snapshot: Mapping[str, Any]) -> dict[str, float]:
    """Flatten top-level numeric fields and most-recent vital/lab observations."""
    values: dict[str, float] = {}
    for key, value in snapshot.items():
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            values[key] = float(value)
    for section in ("vitals", "labs"):
        rows = snapshot.get(section) or []
        if isinstance(rows, list) and rows and isinstance(rows[-1], Mapping):
            for key, value in rows[-1].items():
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    values[key] = float(value)
    return values


def feature_matrix(rows: Sequence[Mapping[str, Any]], feature_names: Sequence[str]) -> np.ndarray:
    """Return a stable, finite feature matrix; unavailable values become 0."""
    matrix = []
    for row in rows:
        values = latest_measurements(row)
        matrix.append([values.get(name, 0.0) for name in feature_names])
    result = np.asarray(matrix, dtype=float)
    return np.nan_to_num(result, nan=0.0, posinf=0.0, neginf=0.0)


def predict_artifact(artifact: Mapping[str, Any], snapshot: Mapping[str, Any]) -> dict[str, Any]:
    """Predict with a versioned artifact and return probability when available."""
    model = artifact["model"]
    feature_names = artifact["feature_names"]
    X = feature_matrix([snapshot], feature_names)
    prediction = model.predict(X)[0]
    result: dict[str, Any] = {
        "prediction": int(prediction) if isinstance(prediction, (int, np.integer)) else str(prediction),
        "model_version": artifact.get("model_version", "unknown"),
        "feature_names": list(feature_names),
        "clinical_use": "research_only_not_for_diagnosis_or_treatment",
    }
    if hasattr(model, "predict_proba"):
        probabilities = model.predict_proba(X)[0]
        classes = list(getattr(model, "classes_", range(len(probabilities))))
        result["probabilities"] = {str(label): float(value) for label, value in zip(classes, probabilities)}
        result["risk_score"] = float(probabilities[-1])
    return result
