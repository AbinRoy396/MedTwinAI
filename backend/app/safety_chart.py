"""Synthetic safety projection. Dates represent whole days, never inferred instants."""
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

UNITS = {"egfr": "mL/min/1.73 m²", "creatinine": "mg/dL", "uacr": "mg/g",
         "potassium": "mmol/L", "sodium": "mmol/L", "alt": "U/L", "ast": "U/L",
         "bilirubin": "mg/dL", "systolic": "mmHg", "diastolic": "mmHg",
         "glucose": "mg/dL", "hba1c": "%"}


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True,
                              str_min_length=1, str_max_length=120, allow_inf_nan=False)
    source: str = "synthetic fixture"


class Observation(Record):
    code: str
    measured: date
    value: float = Field(ge=0, strict=True)
    unit: str
    quality: Literal["verified", "unverified", "conflicting"]

    @model_validator(mode="after")
    def valid_unit(self):
        if UNITS.get(self.code) != self.unit:
            raise ValueError("Unsupported measurement or unit")
        return self


class Course(Record):
    recorded_name: str
    strength: str | None = None
    formulation: str | None = None
    route: str | None = None
    schedule: str | None = None
    started: date | None = None
    stopped: date | None = None

    @model_validator(mode="after")
    def ordered(self):
        if self.started and self.stopped and self.started > self.stopped:
            raise ValueError("Invalid course interval")
        return self


class Symptom(Record):
    symptom: str
    onset_day: date | None = None


class Chart(BaseModel):
    model_config = ConfigDict(extra="forbid")
    synthetic: Literal[True]
    as_of: date
    conditions: list[str]
    allergies: list[str]
    medications: list[Course]
    symptoms: list[Symptom]
    observations: list[Observation]

    @model_validator(mode="after")
    def historical(self):
        dates = [o.measured for o in self.observations] + [s.onset_day for s in self.symptoms]
        dates += [d for m in self.medications for d in (m.started, m.stopped)]
        if any(d and d > self.as_of for d in dates):
            raise ValueError("Future evidence is outside the snapshot")
        return self
