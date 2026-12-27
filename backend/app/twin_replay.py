"""Replay an authorized, append-only observation stream without modifying the chart."""
from datetime import datetime, timezone

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from ai.digital_twin.models import VitalSign, VitalType
from .twin_simulation import Settings, simulate


class Revision(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True, allow_inf_nan=False)
    patient: str = Field(min_length=1)
    encounter: str = Field(min_length=1)
    source: str = Field(min_length=1)
    reference: str = Field(min_length=1)
    measured: AwareDatetime
    recorded: AwareDatetime
    indicator: VitalType
    unit: str = Field(min_length=1)
    value: float | None  # explicit None withdraws the previous reading

    @model_validator(mode="after")
    def valid(self):
        if any(x.strip() != x for x in (self.patient, self.encounter, self.source, self.reference, self.unit)):
            raise ValueError("ambiguous identity or unit")
        if self.measured.astimezone(timezone.utc) > self.recorded.astimezone(timezone.utc):
            raise ValueError("measurement after recording")
        return self


def replay(patient, encounter, cutoff: datetime, settings: Settings, *, authorize, load):
    """Resolve corrections as of cutoff. Reject ambiguous ties instead of picking by order."""
    if (any(type(x) is not str or not x or x.strip() != x for x in (patient, encounter))
            or not isinstance(cutoff, datetime) or cutoff.utcoffset() is None):
        raise ValueError("invalid scope")
    if authorize(patient, encounter) is not True:
        raise PermissionError("encounter access unavailable")
    cutoff = cutoff.astimezone(timezone.utc)
    events = {}
    for row in load(patient, encounter, cutoff):
        if not isinstance(row, Revision) or (row.patient, row.encounter) != (patient, encounter):
            raise ValueError("scope mismatch")
        stamp = row.recorded.astimezone(timezone.utc)
        if stamp > cutoff:
            continue
        history = events.setdefault((row.source, row.reference), {})
        if stamp in history and history[stamp] != row:
            raise ValueError("conflicting revisions")
        history[stamp] = row
    points = []
    for key in sorted(events):
        history = events[key]
        row = history[max(history)]
        if any(old.indicator != row.indicator for old in history.values()):
            raise ValueError("reference reused across indicators")
        if row.value is not None:
            points.append(VitalSign(row.indicator, row.value, row.unit, row.measured,
                                    source=row.source, recorded_at=row.recorded))
    return simulate(points, settings, cutoff=cutoff)


class RevisionBuffer:
    """Single-encounter synthetic/offline replay. Process-local, no shared cache."""

    def __init__(self, patient, encounter):
        from threading import Lock
        self._scope = (patient, encounter)
        self._events = {}
        self._lock = Lock()

    def append(self, row, *, authorize):
        if authorize(*self._scope) is not True:
            raise PermissionError("encounter write unavailable")
        if not isinstance(row, Revision) or (row.patient, row.encounter) != self._scope:
            raise ValueError("scope mismatch")
        key = row.source, row.reference, row.recorded.astimezone(timezone.utc)
        with self._lock:
            existing = self._events.get(key)
            if existing is not None and existing != row:
                raise ValueError("conflicting revisions")
            self._events[key] = row

    def snapshot(self, cutoff, settings, *, authorize):
        def load(*_):
            with self._lock:
                return tuple(self._events.values())
        return replay(*self._scope, cutoff, settings, authorize=authorize, load=load)
