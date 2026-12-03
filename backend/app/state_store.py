"""Persistence for the local demo, backed by JSON or PostgreSQL."""

from __future__ import annotations

import json
import os
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
from threading import Lock
from typing import Any

from backend.file_lock import lock_store

STATE_FILE = Path(os.environ.get("MEDTWIN_STATE_FILE") or Path(__file__).resolve().parents[1] / ".medtwinai_state.json")
_LOCK = Lock()
_storage = os.getenv("MEDTWIN_STORAGE", "postgres")
if _storage == "postgres":
    from app import postgres_store
elif _storage != "json":
    raise ValueError("MEDTWIN_STORAGE must be json or postgres.")


def _empty_state() -> dict[str, dict[str, Any]]:
    return {"patients": {}, "twins": {}, "patient_timelines": {}, "predictions": {}, "review_revisions": {}}


def _read_state(path: Path | None = None) -> dict[str, dict[str, Any]]:
    path = STATE_FILE if path is None else path
    if not path.exists():
        return _empty_state()

    data = json.loads(path.read_text(encoding="utf-8"))

    if not isinstance(data, dict):
        raise ValueError("The local workspace state must be a JSON object.")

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
    # JSON state has only ever been used without workspace authentication.
    for prediction in state["predictions"].values():
        review = prediction.get("clinician_review")
        if review is not None:
            review["clinician_id"] = None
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


@contextmanager
def workspace_transaction(write: bool, patient_id: str | None = None):
    if _storage == "postgres":
        with postgres_store.workspace_transaction(write, patient_id):
            yield
    else:
        with lock_store(STATE_FILE):
            with _LOCK:
                _STATE.update(_read_state())
            yield


def get_patient_record(patient_id: str) -> dict[str, Any] | None:
    if _storage == "postgres":
        return postgres_store.read_patient(patient_id)
    with _LOCK:
        patient = _STATE["patients"].get(patient_id)
        return deepcopy(patient) if patient is not None else None


def get_twin_record(patient_id: str) -> dict[str, Any] | None:
    if _storage == "postgres":
        return postgres_store.read_twin(patient_id)
    with _LOCK:
        return deepcopy(_STATE["twins"].get(patient_id))


def get_prediction_record(prediction_id: str) -> dict[str, Any] | None:
    if _storage == "postgres":
        return postgres_store.read_prediction(prediction_id)
    with _LOCK:
        prediction = _STATE["predictions"].get(prediction_id)
        return deepcopy(prediction) if prediction is not None else None


def get_patient_predictions(patient_id: str) -> list[dict[str, Any]]:
    if _storage == "postgres":
        return postgres_store.read_patient_predictions(patient_id)
    with _LOCK:
        return [deepcopy(_STATE["predictions"][key]) for key in _STATE["patient_timelines"].get(patient_id, [])
                if key in _STATE["predictions"]]


def get_patient_profiles(patient_ids: list[str] | None) -> list[dict[str, Any]]:
    if _storage == "postgres":
        return postgres_store.read_profiles(patient_ids)
    with _LOCK:
        return [deepcopy(profile) for key, profile in _STATE["patients"].items()
                if patient_ids is None or key in patient_ids]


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


def save_review_revision(prediction: dict[str, Any], revision: dict[str, Any]) -> None:
    if _storage == "postgres":
        postgres_store.save_review_revision(prediction, revision)
        return
    prediction_id = prediction["prediction_id"]
    with _LOCK:
        state = deepcopy(_STATE)
        revisions = state["review_revisions"].setdefault(prediction_id, [])
        if not revisions:
            prior = state["predictions"][prediction_id].get("clinician_review", {})
            if prior.get("status") in {"accepted", "overridden", "needs_more_information"} and prior.get("reviewed_at"):
                revisions.append({
                    "prediction_id": prediction_id,
                    "actor": None,
                    "decision": prior["status"],
                    "note": prior.get("note"),
                    "reviewed_at": prior["reviewed_at"],
                })
        revisions.append(revision)
        state["predictions"][prediction_id] = prediction
        _write_state(state)
        _STATE.update(state)
