"""Encounter-linked evidence inventory. Does not run inference or infer absence."""

from datetime import datetime, timezone
from typing import Literal
from pydantic import BaseModel, ConfigDict, AwareDatetime, Field, model_validator


class EvidenceLink(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, frozen=True)
    patient: str = Field(min_length=1)
    encounter: str = Field(min_length=1)
    reference: str = Field(min_length=1)
    source: str = Field(min_length=1)
    modality: Literal["ecg", "image", "lab", "medication", "vital", "history", "demographic", "research"]
    observed: AwareDatetime
    available: AwareDatetime
    quality: Literal["accepted", "rejected", "unknown"]

    @model_validator(mode="after")
    def chronology(self):
        if self.available < self.observed:
            raise ValueError("observation is later than availability")
        return self


def inventory(
    patient: str, encounter: str, cutoff: datetime, links: list[EvidenceLink]
):
    """Caller must authorize and resolve the encounter from the patient store first."""
    if not patient.strip() or not encounter.strip() or cutoff.utcoffset() is None:
        raise ValueError("verified encounter and cutoff required")
    result = {
        k: dict(count=0, withheld=0, latest=None)
        for k in ["ecg", "image", "lab", "medication", "vital", "history", "demographic", "research"]
    }
    seen = set()
    for item in links:
        if item.patient != patient or item.encounter != encounter:
            raise ValueError("encounter mismatch")
        if item.available > cutoff:
            continue
        key = (item.source, item.reference)
        if key in seen:
            raise ValueError("duplicate evidence")
        seen.add(key)
        r = result[item.modality]
        if item.quality != "accepted":
            r["withheld"] += 1
            continue
        r["count"] += 1
        dt = item.observed.astimezone(timezone.utc)
        r["latest"] = max(dt, r["latest"] or dt)
    return result


def snapshot(patient, encounter, cutoff, links, *, authorize):
    """Scope the read before fetching evidence. Never return identifiers or scores."""
    if (not isinstance(cutoff, datetime) or cutoff.utcoffset() is None or
            any(not isinstance(k, str) or not k or k.strip() != k for k in (patient, encounter))):
        raise ValueError("invalid scope")
    if authorize(patient, encounter) is not True:
        raise PermissionError("encounter access unavailable")
    rows = inventory(patient, encounter, cutoff, links(patient, encounter, cutoff))
    return {
        "as_of": cutoff.astimezone(timezone.utc),
        "modalities": rows,
        "present": {name: row["count"] > 0 for name, row in rows.items()},
        "age_seconds": {
            name: (cutoff.astimezone(timezone.utc) - row["latest"]).total_seconds()
            if row["latest"] else None for name, row in rows.items()
        },
        "fusion_available": False,
        "diagnostic_approval": False,
    }
