"""Persistence for the local demo, backed by JSON or PostgreSQL."""

from __future__ import annotations

import json
import os
from copy import deepcopy
from pathlib import Path
from threading import Lock
from typing import Any


STATE_FILE = Path(os.environ.get("MEDTWIN_STATE_FILE") or Path(__file__).resolve().parents[1] / ".medtwinai_state.json")
_LOCK = Lock()
_storage = os.getenv("MEDTWIN_STORAGE", "json")
if _storage == "postgres":
    from app import postgres_store
elif _storage != "json":
    raise ValueError("MEDTWIN_STORAGE must be json or postgres.")


def _empty_state() -> dict[str, dict[str, Any]]:
    return {"patients": {}, "twins": {}, "patient_timelines": {}, "predictions": {}}


def _read_state(path: Path | None = None) -> dict[str, dict[str, Any]]:
    path = STATE_FILE if path is None else path
    if not path.exists():
        return _empty_state()

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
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


_STATE = _read_state() if _storage == "json" else _empty_state()


def _write_state(state: dict[str, dict[str, Any]]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    temp_file = STATE_FILE.with_suffix(".tmp")
    temp_file.write_text(json.dumps(state, indent=2, sort_keys=True), encoding="utf-8")
    temp_file.replace(STATE_FILE)


def snapshot() -> dict[str, dict[str, Any]]:
    if _storage == "postgres":
        return postgres_store.read_snapshot()
    with _LOCK:
        return deepcopy(_STATE)


def get_patient_record(patient_id: str) -> dict[str, Any] | None:
    with _LOCK:
        patient = _STATE["patients"].get(patient_id)
        return deepcopy(patient) if patient is not None else None


def get_twin_record(patient_id: str) -> dict[str, Any] | None:
    if _storage == "postgres":
        return postgres_store.read_twin(patient_id)
    with _LOCK:
        return deepcopy(_STATE["twins"].get(patient_id))


def get_prediction_record(prediction_id: str) -> dict[str, Any] | None:
    with _LOCK:
        prediction = _STATE["predictions"].get(prediction_id)
        return deepcopy(prediction) if prediction is not None else None


def get_patient_prediction_ids(patient_id: str) -> list[str]:
    with _LOCK:
        return list(_STATE["patient_timelines"].get(patient_id, []))


def save_patient_record(patient_payload: dict[str, Any], twin: dict[str, Any] | None = None) -> None:
    save_patient_records([(patient_payload, twin)])


def save_patient_records(records: list[tuple[dict[str, Any], dict[str, Any] | None]]) -> None:
    if _storage == "postgres":
        postgres_store.save_patients(records)
        return
    with _LOCK:
        state = deepcopy(_STATE)
        for patient_payload, twin in records:
            patient_id = patient_payload["patient_id"]
            state["patients"][patient_id] = patient_payload
            if twin is not None:
                state["twins"][patient_id] = twin
            state["patient_timelines"].setdefault(patient_id, [])
        _write_state(state)
        _STATE.update(state)


def save_prediction_record(prediction_payload: dict[str, Any]) -> None:
    if _storage == "postgres":
        postgres_store.save_prediction(prediction_payload)
        return
    prediction_id = prediction_payload["prediction_id"]
    patient_id = prediction_payload.get("patient_id")
    with _LOCK:
        state = deepcopy(_STATE)
        state["predictions"][prediction_id] = prediction_payload
        if patient_id:
            prediction_ids = state["patient_timelines"].setdefault(patient_id, [])
            if prediction_id not in prediction_ids:
                prediction_ids.append(prediction_id)
        _write_state(state)
        _STATE.update(state)
