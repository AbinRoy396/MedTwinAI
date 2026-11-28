from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List

from ai.digital_twin.models import (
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
        allergies = _coerce_list(record.get("allergies"))
        labs = _coerce_mapping(record.get("labs") or record.get("lab_values") or record.get("lab_results"))
        vitals = _coerce_mapping(record.get("vitals") or record.get("vital_signs") or record.get("vital_values"))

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
            "labs": labs,
            "vitals": vitals,
            "medication_history": medication_history,
            "encounter_date": parse_encounter_date(
                record.get("encounter_date") or record.get("date") or datetime.now(timezone.utc)
            ),
        }
        if normalized["allergies"] and normalized["allergies"][0].lower() in {"none", "n/a", "unknown"}:
            normalized["allergies"] = []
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
                    dose="standard dose",
                    route="oral",
                    frequency="daily",
                    event_type=EventType.MEDICATION_START,
                    started_at=normalized["encounter_date"],
                    indication="Imported from EHR medication list",
                )
            )

        for med in normalized["medication_history"]:
            if not isinstance(med, dict):
                continue
            drug_name = str(med.get("drug_name") or med.get("name") or med.get("medication") or "unknown").strip()
            if not drug_name:
                continue
            timeline.patient.current_medications.append(
                MedicationEvent(
                    drug_name=drug_name,
                    dose=str(med.get("dose") or "standard dose"),
                    route=str(med.get("route") or "oral"),
                    frequency=str(med.get("frequency") or "daily"),
                    event_type=EventType.MEDICATION_START,
                    started_at=parse_encounter_date(med.get("started_at") or normalized["encounter_date"]),
                    stopped_at=parse_encounter_date(med["stopped_at"]) if med.get("stopped_at") else None,
                    indication=med.get("indication"),
                    prescriber=med.get("prescriber"),
                    notes=med.get("notes"),
                )
            )

        for key, value in normalized["vitals"].items():
            vital_name = _VITAL_ALIASES.get(str(key).lower(), str(key).lower().replace(" ", "_"))
            try:
                vital_type = VitalType(vital_name)
            except ValueError:
                continue
            timeline.add_vital_sign(
                VitalSign(
                    vital_type=vital_type,
                    value=float(value),
                    unit=_infer_unit(vital_name),
                    measured_at=normalized["encounter_date"],
                    source="ehr_import",
                    is_abnormal=_is_abnormal(vital_type, float(value)),
                )
            )

        for key, value in normalized["labs"].items():
            vital_name = _VITAL_ALIASES.get(str(key).lower(), str(key).lower().replace(" ", "_"))
            try:
                vital_type = VitalType(vital_name)
            except ValueError:
                continue
            timeline.add_vital_sign(
                VitalSign(
                    vital_type=vital_type,
                    value=float(value),
                    unit=_infer_unit(vital_name),
                    measured_at=normalized["encounter_date"],
                    source="ehr_import",
                    is_abnormal=_is_abnormal(vital_type, float(value)),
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
