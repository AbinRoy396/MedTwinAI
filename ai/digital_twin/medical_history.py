"""Read-only clinical history projection over the existing Digital Twin."""

from datetime import datetime, timezone
from hashlib import sha256

from ai.digital_twin.models import DigitalTwinTimeline, EventType, MedicationEvent

LAB_TYPES = {
    "glucose", "hba1c", "creatinine", "egfr", "total_cholesterol", "ldl_cholesterol",
    "hdl_cholesterol", "triglycerides", "potassium", "sodium", "alt", "ast",
    "bilirubin", "albumin", "inr", "wbc", "hemoglobin", "platelets",
}


def utc(timestamp: datetime) -> datetime:
    return timestamp.replace(tzinfo=timezone.utc) if timestamp.tzinfo is None else timestamp.astimezone(timezone.utc)


def medication_active(medication: MedicationEvent, at: datetime) -> bool:
    if medication.event_type == EventType.MEDICATION_STOP and (
        medication.started_at is None or medication.stopped_at is None
    ):
        return False
    return (
        (medication.started_at is None or utc(medication.started_at) <= at)
        and (medication.stopped_at is None or at < utc(medication.stopped_at))
    )


def active_medications(timeline: DigitalTwinTimeline, at: datetime | None = None) -> list[MedicationEvent]:
    at = at or datetime.now(timezone.utc)
    return [medication for medication in timeline.patient.current_medications if medication_active(medication, at)]


def close_medication_courses(medications: list[MedicationEvent], drug_name: str, at: datetime) -> None:
    for medication in medications:
        if medication.drug_name.strip().casefold() == drug_name.strip().casefold() and medication_active(medication, at):
            medication.stopped_at = at


def chart_measurements(timeline: DigitalTwinTimeline):
    return sorted(timeline.vital_signs, key=lambda item: (utc(item.measured_at), utc(item.recorded_at)))


def normalized_unit(unit: str) -> str:
    return unit.casefold().replace("²", "2").replace(" ", "").replace("^", "")


def _projection_id(kind: str, *identity: object) -> str:
    return f"{kind}-" + sha256(repr(identity).encode()).hexdigest()[:32]


def normalized_history(timeline: DigitalTwinTimeline) -> list[dict]:
    patient = timeline.patient
    entries: dict[str, dict] = {}
    measurements = chart_measurements(timeline)
    observed = {
        (item.vital_type.value, item.value, item.unit, utc(item.measured_at), item.source)
        for item in measurements
    }

    def add(event_id, kind, occurred_at, recorded_at, source, data, **metadata):
        entries.setdefault(event_id, {
            "patient_id": patient.patient_id, "event_id": event_id, "event_type": kind,
            "occurred_at": utc(occurred_at) if occurred_at else None,
            "recorded_at": utc(recorded_at) if recorded_at else None, "source": source,
            "verification_status": "unverified", "data": data, **metadata,
        })

    successors = {event.metadata.get("corrects_event_id"): event.event_id for event in timeline.clinical_events
                  if event.event_type is EventType.MANUAL_ENTRY}
    represented_conditions = set()
    for event in timeline.clinical_events:
        kind = event.event_type
        if kind == EventType.VITALS and event.description == f"Recorded via {event.source}":
            value = event.metadata.get("value")
            name = event.metadata.get("vital_type")
            unit = event.metadata.get("unit")
            if isinstance(name, str) and isinstance(value, (int, float)) and isinstance(unit, str):
                if (name, value, unit, utc(event.occurred_at), event.source) in observed:
                    continue
        if kind in {EventType.CONSULTATION, EventType.PATIENT_REPORT}:
            metadata = event.metadata
            details = metadata.get("details", {})
            flags = []
            if kind == EventType.PATIENT_REPORT:
                if details.get("value") is None:
                    flags.append("missing_value")
                if not details.get("unit"):
                    flags.append("missing_unit")
            add(event.event_id, kind.value, event.occurred_at, event.recorded_at, event.source,
                {"title": event.title, **details}, author=metadata.get("author"),
                verification_status=metadata.get("verification_status", "unverified"),
                document_reference=metadata.get("document_reference"), corrects_event_id=metadata.get("corrects_event_id"),
                quality_flags=flags)
            for diagnosis in dict.fromkeys(details.get("diagnoses", [])):
                represented_conditions.add(diagnosis.casefold())
                add(_projection_id("consultation-diagnosis", event.event_id, diagnosis), "diagnosis",
                    event.occurred_at, event.recorded_at, event.source,
                    {"condition": diagnosis, "linked_event_id": event.event_id},
                    author=metadata.get("author"), document_reference=metadata.get("document_reference"),
                    verification_status=metadata.get("verification_status", "unverified"))
            if metadata.get("document_reference"):
                add(_projection_id("document-reference", event.event_id), "document_reference", None,
                    event.recorded_at, event.source, {"linked_event_id": event.event_id},
                    author=metadata.get("author"), document_reference=metadata["document_reference"],
                    verification_status="unverified")
            continue
        if kind is EventType.MANUAL_ENTRY:
            metadata = event.metadata
            add(event.event_id, kind.value, event.occurred_at, event.recorded_at, event.source,
                {"title": event.title, "details": metadata["details"], "superseded_by": successors.get(event.event_id)},
                author=metadata["author"], verification_status="clinician_recorded",
                corrects_event_id=metadata["corrects_event_id"])
            continue
        if kind == EventType.DIAGNOSIS:
            represented_conditions.add(event.title.casefold())
        add(event.event_id, kind.value, event.occurred_at, event.recorded_at, event.source,
            {"title": event.title, "description": event.description, "details": event.metadata})

    for condition in patient.primary_conditions:
        if condition.casefold() not in represented_conditions:
            add(_projection_id("condition", condition), "diagnosis", None, None, "chart_profile", {"condition": condition})

    same_time: dict[tuple, dict[str, set]] = {}
    for observation in measurements:
        group = same_time.setdefault((observation.vital_type, utc(observation.measured_at)), {})
        group.setdefault(normalized_unit(observation.unit), set()).add(observation.value)
    for observation in measurements:
        name = observation.vital_type.value
        unit = normalized_unit(observation.unit)
        group = same_time[(observation.vital_type, utc(observation.measured_at))]
        quality_flags = []
        if not unit:
            quality_flags.append("missing_unit")
        if len(group) > 1:
            quality_flags.append("different_units_at_same_time")
        if len(group[unit]) > 1:
            quality_flags.append("conflicting_values_at_same_time")
        add(_projection_id("measurement", name, observation.value, observation.unit, utc(observation.measured_at),
                           utc(observation.recorded_at), observation.source),
            "lab_result" if name in LAB_TYPES else "vitals", observation.measured_at,
            observation.recorded_at, observation.source,
            {"name": name, "value": observation.value, "unit": observation.unit}, quality_flags=quality_flags)
    for medication in patient.current_medications:
        data = {"drug": medication.drug_name, "dose": medication.dose, "route": medication.route,
                "frequency": medication.frequency, "started_at": medication.started_at, "stopped_at": medication.stopped_at}
        add(_projection_id("medication", medication.drug_name, medication.dose, medication.route, medication.frequency,
                           medication.started_at, medication.recorded_at), medication.event_type.value,
            medication.stopped_at if medication.event_type == EventType.MEDICATION_STOP else medication.started_at,
            medication.recorded_at, medication.source, data, author=medication.prescriber)
    for allergy in patient.allergy_records:
        add(_projection_id("allergy", allergy.substance, allergy.recorded_at, tuple(allergy.reactions)),
            "allergy", None, allergy.recorded_at, allergy.source,
            {"substance": allergy.substance, "reactions": allergy.reactions, "severity": allergy.severity})
    for prediction in timeline.predictions:
        add(f"prediction-{prediction['prediction_id']}", "prediction", prediction["generated_at"], prediction["generated_at"],
            "model", {"prediction_id": prediction["prediction_id"], "condition": prediction["condition"],
                      "category": prediction["risk_category"]})
    for check in timeline.drug_safety_checks:
        if "check_id" in check:
            recorded = datetime.fromisoformat(str(check["saved_at"]).replace("Z", "+00:00"))
            add(f"medication-check-{check['check_id']}", "medication_check", recorded, recorded, "saved_assessment",
                {"check_id": check["check_id"], "assessment": check["assessment"]})

    earliest = datetime.min.replace(tzinfo=timezone.utc)
    return sorted(entries.values(), key=lambda event: (
        event["occurred_at"] is None, event["occurred_at"] or earliest,
        event["recorded_at"] or earliest, event["event_id"],
    ))
