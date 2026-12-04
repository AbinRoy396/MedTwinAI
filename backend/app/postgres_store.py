"""PostgreSQL storage for the synthetic demo."""

import json
from collections.abc import Mapping
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection
from fastapi import HTTPException

from app.database import engine

_workspace_connection: ContextVar[Connection | None] = ContextVar("workspace_connection", default=None)


def lock_workspace_scope(connection: Connection, write: bool, patient_id: str | None = None) -> None:
    """Acquire the workspace locks on a caller-owned transaction."""
    if write and patient_id is None:
        connection.execute(text("SELECT pg_advisory_xact_lock(49172023)"))
    else:
        connection.execute(text("SELECT pg_advisory_xact_lock_shared(49172023)"))
    if patient_id is not None:
        statement = (
            "SELECT pg_advisory_xact_lock(49172, hashtext(:patient_id))" if write
            else "SELECT pg_advisory_xact_lock_shared(49172, hashtext(:patient_id))"
        )
        connection.execute(text(statement), {"patient_id": patient_id})


@contextmanager
def workspace_transaction(write: bool, patient_id: str | None = None):
    """Coordinate scoped operations with workspace-wide bulk writes."""
    with engine.begin() as connection:
        lock_workspace_scope(connection, write, patient_id)
        if patient_id is not None:
            from app import workspace

            request = workspace.current_request.get()
            user = getattr(request.state, "user", None) if request is not None else None
            if user is not None and user["role"] in {"patient", "doctor"}:
                active = connection.execute(text("""
                    SELECT medtwin_lock_assignment(:username, :patient)
                """), {"username": user["username"], "patient": patient_id}).scalar_one()
                if not active:
                    raise HTTPException(403, "Patient access is no longer active.")
        token = _workspace_connection.set(connection)
        try:
            yield connection
        finally:
            _workspace_connection.reset(token)


@contextmanager
def state_connection(write: bool = False):
    active = _workspace_connection.get()
    if active is not None:
        yield active
    else:
        with workspace_transaction(write) as connection:
            yield connection


def migrate(bind=None, *, directory: Path | None = None) -> None:
    """Apply the versioned ledger through one transaction and one advisory lock."""
    migrations = directory if directory is not None else Path(__file__).resolve().parents[1] / "migrations"
    target = engine if bind is None else bind
    with target.begin() as connection:
        if int(connection.exec_driver_sql("SHOW server_version_num").scalar_one()) // 10_000 != 16:
            raise RuntimeError("workspace_database_version_unsupported")
        connection.execute(text("SELECT pg_advisory_xact_lock(49172021)"))
        connection.exec_driver_sql(
            "CREATE TABLE IF NOT EXISTS medtwin_schema_migrations (version text PRIMARY KEY)"
        )
        applied = set(connection.execute(text("SELECT version FROM medtwin_schema_migrations")).scalars())
        for migration in sorted(migrations.glob("*.sql")):
            if migration.stem in applied:
                continue
            connection.exec_driver_sql(migration.read_text(encoding="utf-8"), execution_options={"no_parameters": True})
            connection.execute(
                text("INSERT INTO medtwin_schema_migrations (version) VALUES (:version)"),
                {"version": migration.stem},
            )


def _save_patient(connection: Connection, patient: Mapping[str, Any], twin: Mapping[str, Any] | None) -> None:
    connection.execute(text("""
        INSERT INTO medtwin_patients (patient_id, profile, twin)
        VALUES (:patient_id, CAST(:profile AS jsonb), CAST(:twin AS jsonb))
        ON CONFLICT (patient_id) DO UPDATE
        SET profile = excluded.profile, twin = COALESCE(excluded.twin, medtwin_patients.twin)
    """), {"patient_id": patient["patient_id"], "profile": json.dumps(patient), "twin": json.dumps(twin) if twin else None})


def save_patients(records: list[tuple[dict[str, Any], dict[str, Any] | None]]) -> None:
    with state_connection(write=True) as connection:
        for patient, twin in records:
            _save_patient(connection, patient, twin)


def _save_prediction(connection: Connection, prediction: Mapping[str, Any]) -> None:
    connection.execute(text("""
        INSERT INTO medtwin_predictions (prediction_id, patient_id, generated_at, payload)
        VALUES (:prediction_id, :patient_id, CAST(:generated_at AS timestamptz), CAST(:payload AS jsonb))
        ON CONFLICT (prediction_id) DO UPDATE SET payload = excluded.payload
    """), {
        "prediction_id": prediction["prediction_id"],
        "patient_id": prediction.get("patient_id"),
        "generated_at": prediction["generated_at"],
        "payload": json.dumps(prediction),
    })


def save_prediction(prediction: Mapping[str, Any]) -> None:
    with state_connection(write=True) as connection:
        _save_prediction(connection, prediction)


def _append_review(connection: Connection, revision: Mapping[str, Any]) -> None:
    connection.execute(text("""
        INSERT INTO medtwin_review_revisions (prediction_id, actor, decision, note, reviewed_at)
        VALUES (:prediction_id, :actor, :decision, :note, CAST(:reviewed_at AS timestamptz))
    """), revision)


def save_review_revision(prediction: Mapping[str, Any], revision: Mapping[str, Any]) -> None:
    with state_connection(write=True) as connection:
        _append_review(connection, revision)
        _save_prediction(connection, prediction)


def read_clinical_retry(identity):
    with state_connection() as connection:
        return connection.execute(text("""
            SELECT request_digest, response FROM medtwin_clinical_idempotency
            WHERE actor = :actor AND action = :action AND resource = :resource AND request_key = :request_key
        """), identity).mappings().one_or_none()


def save_clinical_retry(identity, digest, response):
    with state_connection(write=True) as connection:
        connection.execute(text("""
            INSERT INTO medtwin_clinical_idempotency
                (actor, action, resource, request_key, request_digest, response)
            VALUES (:actor, :action, :resource, :request_key, :digest, CAST(:response AS jsonb))
        """), {**identity, "digest": digest, "response": json.dumps(response, allow_nan=False)})


def read_twin(patient_id: str) -> dict[str, Any] | None:
    with state_connection() as connection:
        return connection.execute(
            text("SELECT twin FROM medtwin_patients WHERE patient_id = :patient_id"),
            {"patient_id": patient_id},
        ).scalar_one_or_none()


def read_patient(patient_id: str) -> dict[str, Any] | None:
    with state_connection() as connection:
        return connection.execute(
            text("SELECT profile FROM medtwin_patients WHERE patient_id = :patient_id"),
            {"patient_id": patient_id},
        ).scalar_one_or_none()


def read_profiles(patient_ids: list[str] | None) -> list[dict[str, Any]]:
    with state_connection() as connection:
        if patient_ids is None:
            return list(connection.execute(text("SELECT profile FROM medtwin_patients ORDER BY patient_id")).scalars())
        return list(connection.execute(text("""
            SELECT profile FROM medtwin_patients WHERE patient_id = ANY(:ids) ORDER BY patient_id
        """), {"ids": patient_ids}).scalars())


def read_prediction(prediction_id: str) -> dict[str, Any] | None:
    with state_connection() as connection:
        return connection.execute(
            text("SELECT payload FROM medtwin_predictions WHERE prediction_id = :id"),
            {"id": prediction_id},
        ).scalar_one_or_none()


def read_patient_predictions(patient_id: str) -> list[dict[str, Any]]:
    with state_connection() as connection:
        return list(connection.execute(text("""
            SELECT payload FROM medtwin_predictions WHERE patient_id = :patient_id
            ORDER BY generated_at, prediction_id
        """), {"patient_id": patient_id}).scalars())


def read_snapshot() -> dict[str, dict[str, Any]]:
    state: dict[str, dict[str, Any]] = {"patients": {}, "twins": {}, "patient_timelines": {}, "predictions": {}}
    with state_connection() as connection:
        for patient_id, profile, twin in connection.execute(text(
            "SELECT patient_id, profile, twin FROM medtwin_patients ORDER BY patient_id"
        )):
            state["patients"][patient_id] = profile
            if twin is not None:
                state["twins"][patient_id] = twin
        for prediction_id, patient_id, payload in connection.execute(text("""
            SELECT prediction_id, patient_id, payload FROM medtwin_predictions
            ORDER BY generated_at, prediction_id
        """)):
            state["predictions"][prediction_id] = payload
            if patient_id is not None:
                state["patient_timelines"].setdefault(patient_id, []).append(prediction_id)
    return state


def import_legacy_state(state: dict[str, dict[str, Any]]) -> None:
    """Import a stopped demo's JSON state in one transaction."""
    with workspace_transaction(write=True), state_connection() as connection:
        existing_patients = set(connection.execute(text("SELECT patient_id FROM medtwin_patients")).scalars())
        existing_predictions = set(connection.execute(text("SELECT prediction_id FROM medtwin_predictions")).scalars())
        for patient_id, patient in state["patients"].items():
            if patient_id in existing_patients:
                continue
            _save_patient(connection, patient, state["twins"].get(patient_id))
            existing_patients.add(patient_id)
        for prediction in state["predictions"].values():
            if prediction["prediction_id"] in existing_predictions:
                continue
            patient_id = prediction.get("patient_id")
            if patient_id is not None and patient_id not in existing_patients:
                _save_patient(connection, {
                    "patient_id": patient_id,
                    "display_name": "Recovered demo profile",
                    "created_at": prediction["generated_at"],
                    "sex": "not_recorded",
                }, None)
                existing_patients.add(patient_id)
            review = prediction.get("clinician_review")
            if review is not None:
                prediction = {**prediction, "clinician_review": {**review, "clinician_id": None}}
            _save_prediction(connection, prediction)
            prediction_id = prediction["prediction_id"]
            revisions = state.get("review_revisions", {}).get(prediction_id, [])
            if not revisions:
                if review and review.get("status") in {"accepted", "overridden", "needs_more_information"} and review.get("reviewed_at"):
                    revisions = [{
                        "decision": review["status"], "note": review.get("note"), "reviewed_at": review["reviewed_at"],
                    }]
            for revision in revisions:
                _append_review(connection, {**revision, "prediction_id": prediction_id, "actor": None})
