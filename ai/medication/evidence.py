"""Offline, fail-closed intake for adjudicated research records. No inference."""

from typing import Literal
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator


class Record(BaseModel):
    model_config = ConfigDict(
        extra="forbid", allow_inf_nan=False, str_strip_whitespace=True, frozen=True
    )


class Exposure(Record):
    drug: str = Field(min_length=1)
    dose: float = Field(gt=0, strict=True)
    unit: str = Field(min_length=1)
    start: AwareDatetime
    end: AwareDatetime

    @model_validator(mode="after")
    def interval(self):
        if self.end <= self.start:
            raise ValueError("Invalid exposure interval")
        return self


class Outcome(Record):
    subject_key: str = Field(min_length=1)
    source: str = Field(min_length=1)
    review_key: str = Field(min_length=1)
    endpoint_protocol: str = Field(min_length=1)
    split: Literal["development", "replication", "confirmation"]
    task: Literal["adr", "ddi", "response"]
    exposure: Exposure
    concurrent: Exposure | None = None
    features_through: AwareDatetime
    index: AwareDatetime
    observed: AwareDatetime
    followup_end: AwareDatetime
    label: str

    @model_validator(mode="after")
    def check(self):
        labels = {
            "adr": {"event", "no_event"},
            "ddi": {"none", "minor", "moderate", "major"},
            "response": {"response", "nonresponse", "intolerance"},
        }
        if self.label not in labels[self.task]:
            raise ValueError("Unsupported endpoint")
        if not self.features_through <= self.index < self.observed <= self.followup_end:
            raise ValueError("Invalid outcome chronology")
        a, b = self.exposure, self.concurrent
        if not a.start <= self.index < a.end:
            raise ValueError("Exposure absent at index")
        if self.task == "ddi" and b is None:
            raise ValueError("Missing second exposure")
        if b and (
            a.drug.casefold() == b.drug.casefold() or not b.start <= self.index < b.end
        ):
            raise ValueError("Invalid co-exposure")
        return self


def load_records(rows):
    """Require globally reconciled pseudonyms. Verify authorization and review externally."""
    records = []
    assignments = {}
    reviews = set()
    for row in rows:
        item = Outcome.model_validate(row)
        if (
            item.review_key in reviews
            or assignments.get(item.subject_key, item.split) != item.split
        ):
            raise ValueError("Duplicate review or subject overlap")
        assignments[item.subject_key] = item.split
        reviews.add(item.review_key)
        records.append(item)
    return records


class AdjudicatedOutcome(Outcome):
    """Additional mandatory fields for future training, separate from legacy intake."""

    baseline_at: AwareDatetime
    baseline_protocol: str = Field(min_length=1)
    adjudicator_key: str = Field(min_length=1)
    adjudicated_at: AwareDatetime
    required_followup_end: AwareDatetime
    censored_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def complete_window(self):
        if not self.baseline_at <= self.features_through <= self.index:
            raise ValueError("Late baseline")
        if not self.index < self.required_followup_end <= self.followup_end:
            raise ValueError("Incomplete follow-up")
        if not self.observed <= self.required_followup_end <= self.adjudicated_at:
            raise ValueError("Outcome outside reviewed window")
        if (
            self.censored_at is not None
            and self.censored_at <= self.required_followup_end
        ):
            raise ValueError("Censored endpoint")
        return self


def training_records(rows):
    validated = [AdjudicatedOutcome.model_validate(r) for r in rows]
    load_records([r.model_dump(include=set(Outcome.model_fields)) for r in validated])
    if any(r.split != "development" for r in validated):
        raise ValueError("Reserved population")
    return validated
