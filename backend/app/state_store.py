"""Lightweight JSON persistence for demo patients and prediction reviews."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from threading import Lock
from typing import Any


STATE_FILE = Path(__file__).resolve().parents[1] / ".medtwinai_state.json"
_LOCK = Lock()


def _empty_state() -> dict[str, dict[str, Any]]:
    return {"patients": {}, "patient_timelines": {}, "predictions": {}}


def _read_state() -> dict[str, dict[str, Any]]:
    if not STATE_FILE.exists():
        return _empty_state()

    try:
        data = json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return _empty_state()

    if not isinstance(data, dict):
        return _empty_state()

    state = _empty_state()
    for key in state:
        value = data.get(key, {})
        if isinstance(value, dict):
            state[key] = value
    state["patient_timelines"] = {
        patient_id: list(prediction_ids)
        for patient_id, prediction_ids in state["patient_timelines"].items()
        if isinstance(prediction_ids, list)
    }
    return state


_STATE = _read_state()


def _write_state() -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp_file = STATE_FILE.with_suffix(".tmp")
    temp_file.write_text(json.dumps(_STATE, indent=2, sort_keys=True), encoding="utf-8")
    temp_file.replace(STATE_FILE)


def snapshot() -> dict[str, dict[str, Any]]:
    with _LOCK:
        return deepcopy(_STATE)


def get_patient_record(patient_id: str) -> dict[str, Any] | None:
    with _LOCK:
        patient = _STATE["patients"].get(patient_id)
        return deepcopy(patient) if patient is not None else None


def get_prediction_record(prediction_id: str) -> dict[str, Any] | None:
    with _LOCK:
        prediction = _STATE["predictions"].get(prediction_id)
        return deepcopy(prediction) if prediction is not None else None


def get_patient_prediction_ids(patient_id: str) -> list[str]:
    with _LOCK:
        return list(_STATE["patient_timelines"].get(patient_id, []))


def save_patient_record(patient_payload: dict[str, Any]) -> None:
    patient_id = patient_payload["patient_id"]
    with _LOCK:
        _STATE["patients"][patient_id] = deepcopy(patient_payload)
        _STATE["patient_timelines"].setdefault(patient_id, [])
        _write_state()


def save_prediction_record(prediction_payload: dict[str, Any]) -> None:
    prediction_id = prediction_payload["prediction_id"]
    patient_id = prediction_payload.get("patient_id")
    with _LOCK:
        _STATE["predictions"][prediction_id] = deepcopy(prediction_payload)
        if patient_id:
            _STATE["patient_timelines"].setdefault(patient_id, [])
            if prediction_id not in _STATE["patient_timelines"][patient_id]:
                _STATE["patient_timelines"][patient_id].append(prediction_id)
        _write_state()


def update_prediction_review_record(prediction_id: str, clinician_review_payload: dict[str, Any]) -> None:
    with _LOCK:
        prediction = _STATE["predictions"].get(prediction_id)
        if prediction is None:
            return
        prediction["clinician_review"] = deepcopy(clinician_review_payload)
        _write_state()