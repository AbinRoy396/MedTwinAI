"""PostgreSQL storage for the synthetic demo."""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.database import engine


def migrate() -> None:
    migrations = Path(__file__).resolve().parents[1] / "migrations"
    with engine.begin() as connection:
        connection.execute(text("SELECT pg_advisory_xact_lock(49172021)"))
        connection.exec_driver_sql(
            "CREATE TABLE IF NOT EXISTS medtwin_schema_migrations (version text PRIMARY KEY)"
        )
        applied = set(connection.execute(text("SELECT version FROM medtwin_schema_migrations")).scalars())
        for migration in sorted(migrations.glob("*.sql")):
            if migration.stem in applied:
                continue
            connection.exec_driver_sql(migration.read_text(encoding="utf-8"))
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
    with engine.begin() as connection:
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
    with engine.begin() as connection:
        _save_prediction(connection, prediction)


def read_twin(patient_id: str) -> dict[str, Any] | None:
    with engine.connect() as connection:
        return connection.execute(
            text("SELECT twin FROM medtwin_patients WHERE patient_id = :patient_id"),
            {"patient_id": patient_id},
        ).scalar_one_or_none()


def read_snapshot() -> dict[str, dict[str, Any]]:
    state: dict[str, dict[str, Any]] = {"patients": {}, "twins": {}, "patient_timelines": {}, "predictions": {}}
    with engine.connect().execution_options(isolation_level="REPEATABLE READ") as connection:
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
    with engine.begin() as connection:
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
            _save_prediction(connection, prediction)
