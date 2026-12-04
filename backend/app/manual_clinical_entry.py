"""Typed clinician-entered evidence stored in the existing append-only Twin history."""

from datetime import datetime, timezone
from typing import Annotated, Literal
from uuid import UUID

from pydantic import AfterValidator, AwareDatetime, BaseModel, BeforeValidator, ConfigDict, Field, model_validator

from ai.digital_twin.models import ClinicalEvent, DigitalTwinTimeline, EventType
from ai.ehr.document_findings import LABS


def _printable(value: str) -> str:
    value = value.strip()
    if not value or not value.isprintable():
        raise ValueError("Enter nonempty printable text.")
    return value


def _timestamp(value):
    if not isinstance(value, (str, datetime)) or isinstance(value, str) and "T" not in value:
        raise ValueError("Use an ISO 8601 timestamp with a timezone.")
    return value


def _unit(value: str) -> str:
    if not any(char.isalnum() or char in "%°" for char in value):
        raise ValueError("Enter a documented unit.")
    if any(not (char.isalnum() or char in " %°/.*^_()-+·[]{}") for char in value):
        raise ValueError("Enter a documented unit.")
    return value


Text = Annotated[str, Field(min_length=1, max_length=160), AfterValidator(_printable)]
LongText = Annotated[str, Field(min_length=1, max_length=2000), AfterValidator(_printable)]
Unit = Annotated[str, Field(min_length=1, max_length=40), AfterValidator(_printable), AfterValidator(_unit)]
Timestamp = Annotated[AwareDatetime, BeforeValidator(_timestamp)]
Number = Annotated[float, Field(strict=True, allow_inf_nan=False)]
VITAL_UNITS = {
    "heart_rate": ("bpm",), "respiratory_rate": ("breaths/min",), "temperature": ("°C", "°F"),
    "blood_pressure_systolic": ("mmHg",), "blood_pressure_diastolic": ("mmHg",),
    "oxygen_saturation": ("%",), "weight": ("kg",), "height": ("cm",), "bmi": ("kg/m2",),
}


class Detail(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HistoryDetail(Detail):
    kind: Literal["history"]
    description: LongText


class DiagnosisDetail(Detail):
    kind: Literal["diagnosis"]
    name: Text
    code: Text | None = None


class AllergyDetail(Detail):
    kind: Literal["allergy"]
    substance: Text
    reactions: list[Text] = Field(default_factory=list, max_length=12)
    severity: Literal["mild", "moderate", "severe", "unknown"] = "unknown"


class MedicationDetail(Detail):
    kind: Literal["medication"]
    name: Text
    dose: Text | None = None
    route: Text | None = None
    frequency: Text | None = None
    starts_at: Timestamp | None = None
    ends_at: Timestamp | None = None
    status: Literal["clinician_confirmed_active", "historical", "unknown"] = "unknown"
    prescriber: Text | None = None
    reported_source: Text | None = None

    @model_validator(mode="after")
    def validate_dates(self):
        if self.starts_at is not None and self.ends_at is not None and self.ends_at < self.starts_at:
            raise ValueError("End date cannot precede start date.")
        return self


class VitalDetail(Detail):
    kind: Literal["vital"]
    code: Literal["heart_rate", "respiratory_rate", "temperature", "blood_pressure_systolic",
                  "blood_pressure_diastolic", "oxygen_saturation", "weight", "height", "bmi"]
    value: Number
    unit: Unit
    reference_interval: Text | None = None

    @model_validator(mode="after")
    def validate_unit(self):
        if self.unit not in VITAL_UNITS[self.code]:
            raise ValueError("Unit is incompatible with the vital sign.")
        return self


class LabDetail(Detail):
    kind: Literal["lab"]
    name: Text
    code: Text | None = None
    numeric_result: Number | None = None
    textual_result: Text | None = None
    unit: Unit | None = None
    reference_interval: Text | None = None
    specimen: Text | None = None
    collected_at: Timestamp | None = None
    reported_at: Timestamp | None = None
    reported_source: Text | None = None
    interpretation: Text | None = None

    @model_validator(mode="after")
    def validate_result(self):
        known_units = next((units for standard_code, units in LABS.values() if standard_code == self.code), None)
        if self.unit is not None and known_units is not None and self.unit not in known_units:
            raise ValueError("Unit is incompatible with the known laboratory code.")
        if self.numeric_result is not None and self.textual_result is not None:
            raise ValueError("Supply one result representation.")
        if self.collected_at is not None and self.reported_at is not None and self.reported_at < self.collected_at:
            raise ValueError("Report time cannot precede collection time.")
        return self


class NoteDetail(Detail):
    kind: Literal["note"]
    text: LongText


ClinicalDetail = Annotated[
    HistoryDetail | DiagnosisDetail | AllergyDetail | MedicationDetail | VitalDetail | LabDetail | NoteDetail,
    Field(discriminator="kind"),
]


class ManualEntryInput(Detail):
    event_id: UUID
    occurred_at: Timestamp
    title: Text
    corrects_event_id: UUID | None = None
    details: ClinicalDetail

    @model_validator(mode="after")
    def validate_observed_times(self):
        now = datetime.now(timezone.utc)
        observed = [self.occurred_at, getattr(self.details, "collected_at", None),
                    getattr(self.details, "reported_at", None)]
        if any(value is not None and value > now for value in observed):
            raise ValueError("Recorded observations cannot be in the future.")
        if isinstance(self.details, MedicationDetail) and self.details.status == "clinician_confirmed_active":
            if ((self.details.starts_at is not None and self.details.starts_at > self.occurred_at)
                    or (self.details.ends_at is not None and self.details.ends_at <= self.occurred_at)):
                raise ValueError("Medication dates conflict with the stated status at the observation time.")
        return self


class ManualEntryOutput(Detail):
    patient_id: str
    event_id: UUID
    occurred_at: datetime
    recorded_at: datetime
    title: str
    author: str
    source: Literal["clinician_manual"] = "clinician_manual"
    verification_status: Literal["clinician_recorded"] = "clinician_recorded"
    corrects_event_id: UUID | None
    superseded_by: UUID | None
    details: ClinicalDetail


def manual_entries(timeline: DigitalTwinTimeline) -> list[ManualEntryOutput]:
    events = [event for event in timeline.clinical_events if event.event_type is EventType.MANUAL_ENTRY]
    successors = {row.metadata["corrects_event_id"]: row.event_id for row in events
                  if row.metadata["corrects_event_id"] is not None}
    return [ManualEntryOutput(
        patient_id=timeline.patient.patient_id, event_id=row.event_id, occurred_at=row.occurred_at,
        recorded_at=row.recorded_at, title=row.title, author=row.metadata["author"],
        corrects_event_id=row.metadata["corrects_event_id"], superseded_by=successors.get(row.event_id),
        details=row.metadata["details"],
    ) for row in events]


def clinical_identity(details: ClinicalDetail) -> tuple[str, str | None]:
    if isinstance(details, (DiagnosisDetail, LabDetail, MedicationDetail)):
        label = getattr(details, "code", None) or details.name
    elif isinstance(details, AllergyDetail):
        label = details.substance
    elif isinstance(details, VitalDetail):
        label = details.code
    else:
        label = None
    return details.kind, label.casefold() if label else None


def append_entry(timeline: DigitalTwinTimeline, payload: ManualEntryInput, author: str) -> ManualEntryOutput:
    metadata = {"author": author, "verification_status": "clinician_recorded",
                "corrects_event_id": str(payload.corrects_event_id) if payload.corrects_event_id else None,
                "details": payload.details.model_dump(mode="json")}
    identity = str(payload.event_id)
    existing = next((row for row in timeline.clinical_events if row.event_id == identity), None)
    if existing is not None:
        if (existing.event_type, existing.title, existing.occurred_at, existing.metadata) != (
                EventType.MANUAL_ENTRY, payload.title, payload.occurred_at, metadata):
            raise ValueError("entry_conflict")
        return next(row for row in manual_entries(timeline) if row.event_id == payload.event_id)
    if payload.corrects_event_id is not None:
        parent = next((row for row in manual_entries(timeline) if row.event_id == payload.corrects_event_id), None)
        if parent is None or clinical_identity(parent.details) != clinical_identity(payload.details):
            raise ValueError("invalid_predecessor")
        if parent.superseded_by is not None:
            raise ValueError("stale_predecessor")
    recorded_at = datetime.now(timezone.utc)
    timeline.add_event(ClinicalEvent(event_id=identity, event_type=EventType.MANUAL_ENTRY, title=payload.title,
                                     occurred_at=payload.occurred_at.astimezone(timezone.utc),
                                     recorded_at=recorded_at, source="clinician_manual", metadata=metadata))
    timeline.patient.updated_at = recorded_at
    return next(row for row in manual_entries(timeline) if row.event_id == payload.event_id)
