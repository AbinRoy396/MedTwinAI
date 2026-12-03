from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List

from ai.digital_twin.medical_history import close_medication_courses
from ai.digital_twin.models import (
    AllergyRecord,
    ClinicalEvent,
    DigitalTwinPatient,
    DigitalTwinTimeline,
    EventType,
    MedicationEvent,
    VitalSign,
    VitalType,
    create_digital_twin,
)


_VITAL_ALIASES = {
    "bp": "blood_pressure_systolic",
    "systolic_bp": "blood_pressure_systolic",
    "blood_pressure_systolic": "blood_pressure_systolic",
    "blood_pressure_diastolic": "blood_pressure_diastolic",
    "heart_rate": "heart_rate",
    "hr": "heart_rate",
    "temperature": "temperature",
    "respiratory_rate": "respiratory_rate",
    "oxygen_saturation": "oxygen_saturation",
    "spo2": "oxygen_saturation",
    "weight": "weight",
    "weight_kg": "weight",
    "height": "height",
    "height_cm": "height",
    "bmi": "bmi",
    "glucose": "glucose",
    "blood_glucose": "glucose",
    "egfr": "egfr",
    "creatinine": "creatinine",
    "albumin": "albumin",
    "bilirubin": "bilirubin",
    "alt": "alt",
    "ast": "ast",
    "inr": "inr",
    "potassium": "potassium",
    "hemoglobin": "hemoglobin",
    "wbc": "wbc",
    "platelets": "platelets",
}


def _coerce_list(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, list):
        items = []
        for item in value:
            items.extend(_coerce_list(item))
        return list(dict.fromkeys(item.strip() for item in items if item and item.strip()))
    if isinstance(value, tuple):
        items = []
        for item in value:
            items.extend(_coerce_list(item))
        return list(dict.fromkeys(item.strip() for item in items if item and item.strip()))
    if isinstance(value, dict):
        items: List[str] = []
        for item in value.values():
            items.extend(_coerce_list(item))
        return list(dict.fromkeys(item.strip() for item in items if item and item.strip()))
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            return []
        if cleaned.lower() in {"none", "n/a", "null", "unknown"}:
            return []
        if cleaned.startswith("[") or cleaned.startswith("{"):
            try:
                parsed = json.loads(cleaned)
                return _coerce_list(parsed)
            except Exception:
                pass
        parts = re.split(r"[;|\n,]+", cleaned)
        items = [part.strip() for part in parts if part.strip()]
        return list(dict.fromkeys(items))
    string_value = str(value).strip()
    return [string_value] if string_value and string_value.lower() not in {"none", "n/a", "null", "unknown"} else []


def _coerce_mapping(value: Any) -> Dict[str, float]:
    if value is None:
        return {}
    if isinstance(value, dict):
        cleaned: Dict[str, float] = {}
        for key, val in value.items():
            if val is None:
                continue
            try:
                cleaned[str(key).strip()] = float(val)
            except (TypeError, ValueError):
                if isinstance(val, dict):
                    nested = _coerce_mapping(val)
                    cleaned.update({f"{key}.{nested_key}": nested_val for nested_key, nested_val in nested.items()})
                elif isinstance(val, str):
                    try:
                        cleaned[str(key).strip()] = float(str(val).strip())
                    except ValueError:
                        continue
        return cleaned
    if isinstance(value, str):
        cleaned = value.strip()
        if not cleaned:
            return {}
        if cleaned.lower() in {"none", "n/a", "null", "unknown"}:
            return {}
        if cleaned.startswith("{") or cleaned.startswith("["):
            try:
                parsed = json.loads(cleaned)
                return _coerce_mapping(parsed)
            except Exception:
                pass
        pairs: Dict[str, float] = {}
        for chunk in re.split(r"[;|\n,]+", cleaned):
            if not chunk or ":" not in chunk:
                continue
            key, val = chunk.split(":", 1)
            try:
                pairs[key.strip()] = float(val.strip())
            except ValueError:
                continue
        return pairs
    return {}


def _parse_optional_int(value: Any, default: int = 0) -> int:
    if value is None:
        return default
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, (int, float)):
        return int(value)
    if isinstance(value, str):
        cleaned = value.strip().lower().replace("years", "").replace("yr", "").replace("y", "")
        if not cleaned:
            return default
        try:
            return int(float(cleaned))
        except ValueError:
            return default
    return default


def parse_encounter_date(value: str | datetime) -> datetime:
    if isinstance(value, str):
        value = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    if not isinstance(value, datetime):
        raise ValueError("Encounter date must be an ISO 8601 date or timestamp.")
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _coerce_allergy_records(value: Any, recorded_at: datetime) -> List[Dict[str, Any]]:
    if value is None:
        return []
    if isinstance(value, str):
        cleaned = value.strip()
        if cleaned.startswith("[") or cleaned.startswith("{"):
            try:
                return _coerce_allergy_records(json.loads(cleaned), recorded_at)
            except json.JSONDecodeError:
                pass
        if cleaned.casefold() in {"", "none", "none known", "no known allergies", "no known drug allergies", "nkda", "unknown", "n/a"}:
            return []
        return [
            {"substance": item, "reactions": [], "recorded_at": recorded_at, "source": "ehr_import"}
            for item in _coerce_list(cleaned)
        ]
    if isinstance(value, dict):
        if any(key in value for key in ("substance", "allergen", "name")):
            values = [value]
        else:
            values = [{"substance": key, "reactions": reactions} for key, reactions in value.items()]
    elif isinstance(value, list):
        values = value
    else:
        return []

    records: List[Dict[str, Any]] = []
    for item in values:
        if isinstance(item, str):
            records.extend(_coerce_allergy_records(item, recorded_at))
            continue
        if not isinstance(item, dict):
            continue
        substance = str(item.get("substance") or item.get("allergen") or item.get("name") or "").strip()
        if not substance:
            continue
        reaction = item.get("reactions", item.get("reaction"))
        records.append({
            "substance": substance,
            "reactions": _coerce_list(reaction),
            "recorded_at": parse_encounter_date(item.get("recorded_at") or item.get("date") or recorded_at),
            "source": str(item.get("source") or "ehr_import"),
            "severity": str(item["severity"]).strip() or None if item.get("severity") else None,
        })
    return records


def _measurement_entries(value: Any, measured_at: datetime) -> List[Dict[str, Any]]:
    if value is None:
        return []
    if isinstance(value, str):
        if value.strip().startswith(("{", "[")):
            try:
                return _measurement_entries(json.loads(value), measured_at)
            except json.JSONDecodeError:
                pass
        value = _coerce_mapping(value)
    if isinstance(value, dict) and any(key in value for key in ("value", "result")) and any(
        key in value for key in ("vital_type", "type", "name", "code")
    ):
        values = [value]
    elif isinstance(value, dict):
        values = []
        for name, item in value.items():
            if isinstance(item, dict):
                values.append({"name": name, **item})
            else:
                values.append({"name": name, "value": item})
    elif isinstance(value, list):
        values = value
    else:
        return []

    entries: List[Dict[str, Any]] = []
    for item in values:
        if not isinstance(item, dict):
            continue
        name = item.get("vital_type") or item.get("type") or item.get("name") or item.get("code")
        raw_value = item.get("value", item.get("result"))
        if not name or raw_value is None:
            continue
        try:
            number = float(raw_value)
        except (TypeError, ValueError):
            continue
        if number != number or abs(number) == float("inf"):
            continue
        entries.append({
            "name": str(name).strip().lower().replace(" ", "_"),
            "value": number,
            "unit": str(item.get("unit") or ""),
            "measured_at": parse_encounter_date(item.get("measured_at") or item.get("timestamp") or measured_at),
            "recorded_at": parse_encounter_date(item.get("recorded_at") or datetime.now(timezone.utc)),
            "source": str(item.get("source") or "ehr_import"),
        })
    return entries


class EHRIngestionPipeline:
    """Convert longitudinal EHR-style data into the digital-twin timeline model."""

    @staticmethod
    def normalize_record(record: Dict[str, Any]) -> Dict[str, Any]:
        sex_value = record.get("sex") or record.get("gender") or "not_recorded"
        normalized_sex = str(sex_value).strip().lower()
        if normalized_sex in {"m", "male"}:
            normalized_sex = "male"
        elif normalized_sex in {"f", "female"}:
            normalized_sex = "female"
        elif normalized_sex in {"intersex", "not_recorded"}:
            normalized_sex = normalized_sex
        elif normalized_sex:
            normalized_sex = "not_recorded"
        else:
            normalized_sex = "not_recorded"

        conditions = _coerce_list(record.get("conditions") or record.get("diagnoses") or record.get("diagnosis"))
        current_medications = _coerce_list(record.get("current_medications") or record.get("medications") or record.get("active_medications"))
        encounter_date = parse_encounter_date(
            record.get("encounter_date") or record.get("date") or datetime.now(timezone.utc)
        )
        raw_allergies = record.get("allergies")
        allergy_records = _coerce_allergy_records(
            record.get("allergy_records") or raw_allergies, encounter_date,
        )
        allergies = list(dict.fromkeys(item["substance"] for item in allergy_records))
        raw_allergy_status = record.get("allergy_status")
        if raw_allergy_status is not None:
            allergy_status = str(raw_allergy_status).strip().casefold()
            if allergy_status not in {"unknown", "none_known", "known"}:
                raise ValueError("Allergy status must be unknown, none_known, or known.")
        elif allergy_records:
            allergy_status = "known"
        elif (
            isinstance(raw_allergies, str)
            and raw_allergies.strip().casefold() in {"none", "none known", "no known allergies", "no known drug allergies", "nkda"}
        ) or (
            isinstance(raw_allergies, list)
            and len(raw_allergies) == 1
            and isinstance(raw_allergies[0], str)
            and raw_allergies[0].strip().casefold() in {"none", "none known", "no known allergies", "no known drug allergies", "nkda"}
        ):
            allergy_status = "none_known"
        else:
            allergy_status = "unknown"
        labs = _coerce_mapping(record.get("labs") or record.get("lab_values") or record.get("lab_results"))
        vitals = _coerce_mapping(record.get("vitals") or record.get("vital_signs") or record.get("vital_values"))
        measurements = [
            *_measurement_entries(record.get("vitals") or record.get("vital_signs") or record.get("vital_values"), encounter_date),
            *_measurement_entries(record.get("labs") or record.get("lab_values") or record.get("lab_results"), encounter_date),
            *_measurement_entries(record.get("measurements"), encounter_date),
        ]
        unique_measurements = []
        seen_measurements = set()
        for item in measurements:
            identity = (item["name"], item["value"], item["unit"], item["measured_at"])
            if identity not in seen_measurements:
                unique_measurements.append(item)
                seen_measurements.add(identity)
        measurements = unique_measurements

        medication_history_raw = record.get("medication_history") or record.get("medications_history")
        if isinstance(medication_history_raw, str):
            try:
                parsed_history = json.loads(medication_history_raw)
                medication_history = parsed_history if isinstance(parsed_history, list) else []
            except Exception:
                medication_history = []
        elif medication_history_raw is None:
            medication_history = []
        elif isinstance(medication_history_raw, list):
            medication_history = medication_history_raw
        else:
            medication_history = []

        normalized = {
            "patient_id": str(record.get("patient_id") or record.get("patientId") or record.get("mrn") or "patient-demo").strip() or "patient-demo",
            "display_name": str(record.get("display_name") or record.get("patient_name") or record.get("name") or "Demo patient").strip() or "Demo patient",
            "age": _parse_optional_int(record.get("age"), default=0),
            "sex": normalized_sex,
            "conditions": list(dict.fromkeys(conditions)),
            "current_medications": list(dict.fromkeys(current_medications)),
            "allergies": list(dict.fromkeys(allergies)),
            "allergy_status": allergy_status,
            "allergy_records": allergy_records,
            "labs": labs,
            "vitals": vitals,
            "measurements": measurements,
            "medication_history": medication_history,
            "encounter_date": encounter_date,
        }
        return normalized

    @staticmethod
    def build_timeline(record: Dict[str, Any], *, register: bool = True) -> DigitalTwinTimeline:
        normalized = EHRIngestionPipeline.normalize_record(record)
        patient = DigitalTwinPatient(
            patient_id=normalized["patient_id"],
            display_name=normalized["display_name"],
            age=normalized["age"],
            sex=normalized["sex"],
            primary_conditions=normalized["conditions"],
            allergies=normalized["allergies"],
            allergy_status=normalized["allergy_status"],
            allergy_records=[AllergyRecord(**item) for item in normalized["allergy_records"]],
        )
        timeline = create_digital_twin(patient) if register else DigitalTwinTimeline(patient)

        for condition in dict.fromkeys(normalized["conditions"]):
            timeline.add_event(
                ClinicalEvent(
                    event_type=EventType.DIAGNOSIS,
                    title=condition,
                    description="Diagnosis imported from EHR ingestion pipeline.",
                    occurred_at=normalized["encounter_date"],
                    source="ehr_import",
                    severity="info",
                    metadata={"condition": condition},
                )
            )

        for medication in dict.fromkeys(normalized["current_medications"]):
            timeline.patient.current_medications.append(
                MedicationEvent(
                    drug_name=medication,
                    dose="",
                    route="",
                    frequency="",
                    event_type=EventType.MEDICATION_START,
                    started_at=normalized["encounter_date"],
                    source="ehr_import",
                    recorded_at=datetime.now(timezone.utc),
                )
            )

        for med in normalized["medication_history"]:
            if not isinstance(med, dict):
                continue
            drug_name = str(med.get("drug_name") or med.get("name") or med.get("medication") or "").strip()
            if not drug_name:
                continue
            event_type_name = str(med.get("event_type") or "medication_start").strip().casefold()
            event_type = EventType(event_type_name)
            if event_type not in {EventType.MEDICATION_START, EventType.MEDICATION_STOP, EventType.MEDICATION_CHANGE}:
                raise ValueError("Invalid medication history event type.")
            stopped_at = parse_encounter_date(med["stopped_at"]) if med.get("stopped_at") else None
            if event_type == EventType.MEDICATION_STOP and stopped_at is None:
                stopped_at = normalized["encounter_date"]
            medication_event = MedicationEvent(
                drug_name=drug_name,
                dose=str(med.get("dose") or ""),
                route=str(med.get("route") or ""),
                frequency=str(med.get("frequency") or ""),
                event_type=event_type,
                started_at=parse_encounter_date(med.get("started_at") or normalized["encounter_date"]),
                stopped_at=stopped_at,
                indication=med.get("indication"),
                prescriber=med.get("prescriber"),
                notes=med.get("notes"),
                source=str(med.get("source") or "ehr_import"),
                recorded_at=parse_encounter_date(med.get("recorded_at") or datetime.now(timezone.utc)),
            )
            if med.get("started_at") and stopped_at and stopped_at < medication_event.started_at:
                raise ValueError("Medication stop precedes start.")
            if event_type == EventType.MEDICATION_STOP and not med.get("started_at"):
                medication_event.started_at = None
            if event_type in {EventType.MEDICATION_STOP, EventType.MEDICATION_CHANGE}:
                stopped_at_for_active = stopped_at or medication_event.started_at or normalized["encounter_date"]
                close_medication_courses(timeline.patient.current_medications, drug_name, stopped_at_for_active)
            timeline.patient.current_medications.append(medication_event)

        for measurement in normalized["measurements"]:
            vital_name = _VITAL_ALIASES.get(measurement["name"], measurement["name"])
            try:
                vital_type = VitalType(vital_name)
            except ValueError:
                continue
            timeline.add_vital_sign(
                VitalSign(
                    vital_type=vital_type,
                    value=measurement["value"],
                    unit=measurement["unit"] or _infer_unit(vital_name),
                    measured_at=measurement["measured_at"],
                    source=measurement["source"],
                    is_abnormal=_is_abnormal(vital_type, measurement["value"]),
                    recorded_at=measurement["recorded_at"],
                )
            )

        patient.updated_at = datetime.now(timezone.utc)
        return timeline


def _infer_unit(vital_name: str) -> str:
    if vital_name in {"blood_pressure_systolic", "blood_pressure_diastolic"}:
        return "mmHg"
    if vital_name in {"heart_rate", "respiratory_rate"}:
        return "/min"
    if vital_name in {"weight", "height"}:
        return "kg" if vital_name == "weight" else "cm"
    if vital_name in {"temperature"}:
        return "C"
    if vital_name in {"oxygen_saturation"}:
        return "%"
    if vital_name in {"creatinine", "bilirubin", "albumin", "potassium", "hemoglobin", "inr", "glucose"}:
        return {
            "creatinine": "mg/dL",
            "bilirubin": "mg/dL",
            "albumin": "g/dL",
            "potassium": "mmol/L",
            "hemoglobin": "g/dL",
            "inr": "ratio",
            "glucose": "mg/dL",
        }[vital_name]
    if vital_name in {"egfr"}:
        return "mL/min/1.73m2"
    return ""


def _is_abnormal(vital_type: VitalType, value: float) -> bool:
    ranges = {
        VitalType.HEART_RATE: value < 50 or value > 110,
        VitalType.BLOOD_PRESSURE_SYSTOLIC: value > 140,
        VitalType.BLOOD_PRESSURE_DIASTOLIC: value > 90,
        VitalType.GLUCOSE: value > 180,
        VitalType.eGFR: value < 60,
        VitalType.CREATININE: value > 1.3,
        VitalType.BILIRUBIN: value > 1.5,
        VitalType.POTASSIUM: value < 3.5 or value > 5.5,
        VitalType.ALBUMIN: value < 3.5,
        VitalType.INR: value > 2.0,
        VitalType.OXYGEN_SATURATION: value < 94,
    }
    return bool(ranges.get(vital_type, False))


def build_digital_twin_from_ehr(record: Dict[str, Any]) -> DigitalTwinTimeline:
    return EHRIngestionPipeline.build_timeline(record)


def ingest_ehr_records(records: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    patient_ids: List[str] = []
    ingested = []
    for record in records:
        timeline = build_digital_twin_from_ehr(record)
        patient_ids.append(timeline.patient.patient_id)
        ingested.append({
            "patient_id": timeline.patient.patient_id,
            "display_name": timeline.patient.display_name,
            "conditions": timeline.patient.primary_conditions,
            "active_medications": [m.drug_name for m in timeline.patient.current_medications if m.stopped_at is None],
            "vital_count": len(timeline.vital_signs),
            "event_count": len(timeline.clinical_events),
        })

    return {
        "ingested_records": len(ingested),
        "patient_ids": patient_ids,
        "patients": ingested,
        "status": "success",
        "summary": {
            "total_patients": len(ingested),
            "total_conditions": sum(len(item["conditions"]) for item in ingested),
            "total_active_medications": sum(len(item["active_medications"]) for item in ingested),
        },
    }


__all__ = [
    "EHRIngestionPipeline",
    "build_digital_twin_from_ehr",
    "ingest_ehr_records",
]
