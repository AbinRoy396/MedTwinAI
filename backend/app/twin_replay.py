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


class RevisionJournal:
    """Research stream, separate from the live chart.

    A trusted caller resolves encounter ownership and returns the authorized
    username inside each transaction. Never trust a caller-supplied user ID.
    """

    def __init__(self, patient, encounter, *, authorize):
        if any(type(x) is not str or not x or x.strip() != x or len(x) > 200
               for x in (patient, encounter)):
            raise ValueError("invalid scope")
        self.patient, self.encounter, self.authorize = patient, encounter, authorize

    def _actor(self, connection, write):
        user = self.authorize(connection, self.patient, self.encounter, write)
        if type(user) is not str or not user.strip():
            raise PermissionError("encounter access unavailable")
        return user

    def _entries(self, connection, cutoff, through_revision=None):
        from sqlalchemy import text
        rows = connection.execute(text("""
            SELECT revision, payload, accepted_at FROM medtwin_twin_revisions
            WHERE patient_id=:p AND encounter=:e AND accepted_at<=:at AND revision<=:last
            ORDER BY revision"""), dict(p=self.patient, e=self.encounter, at=cutoff,
                                       last=through_revision if through_revision is not None else 2147483647))
        history = []
        for index, payload, accepted_at in rows:
            row = Revision.model_validate_json(payload)
            if index != len(history)+1 or (row.patient, row.encounter) != (self.patient, self.encounter):
                raise ValueError("invalid revision history")
            if isinstance(accepted_at, str):
                accepted_at = datetime.fromisoformat(accepted_at)
                if accepted_at.tzinfo is None:
                    accepted_at = accepted_at.replace(tzinfo=timezone.utc)
            accepted_at = accepted_at.astimezone(timezone.utc)
            if row.recorded > accepted_at or accepted_at > cutoff:
                raise ValueError("invalid revision chronology")
            history.append((row, accepted_at))
        return history

    def _rows(self, connection, cutoff, through_revision=None):
        return [row for row, _ in self._entries(connection, cutoff, through_revision)]

    def evidence_snapshot(self, cutoff, *, through_revision=None):
        from . import postgres_store
        from .encounter_evidence import EvidenceLink, snapshot
        if not isinstance(cutoff, datetime) or cutoff.utcoffset() is None:
            raise ValueError("invalid cutoff")
        at = cutoff.astimezone(timezone.utc)
        with postgres_store.workspace_transaction(False, self.patient) as conn:
            self._actor(conn, False)
            entries = self._entries(conn, at, through_revision)
            if through_revision is not None and len(entries) != through_revision:
                raise ValueError("revision unavailable at cutoff")
        current = {(row.source, row.reference): (row, accepted) for row, accepted in entries}
        lab = {"egfr", "glucose", "hba1c", "ldl_cholesterol", "alt", "ast", "bilirubin"}
        from .twin_forecast import egfr_series
        from .twin_multidisease import INDICATORS, indicator_series
        from collections import Counter
        active = [(row, accepted) for row, accepted in current.values() if row.value is not None]
        days = Counter((row.indicator, row.measured.astimezone(timezone.utc).date()) for row, _ in active)
        links = []
        for row, accepted in active:
            key = row.indicator.value
            point = VitalSign(row.indicator, row.value, row.unit, row.measured,
                              source=row.source, recorded_at=row.recorded)
            values = egfr_series([point]) if key == "egfr" else indicator_series([point], key) if key in INDICATORS else []
            quality = "accepted" if values and days[(row.indicator, row.measured.astimezone(timezone.utc).date())] == 1 else "rejected"
            links.append(EvidenceLink(patient=self.patient, encounter=self.encounter,
                                      reference=row.reference, source=row.source,
                                      modality="lab" if key in lab else "vital",
                                      observed=row.measured, available=accepted, quality=quality))
        output = snapshot(self.patient, self.encounter, at, lambda *_: links,
                          authorize=lambda p, e: (p, e) == (self.patient, self.encounter))
        return {**output, "revision": len(entries), "withdrawn": sum(row.value is None for row, _ in current.values()),
                "superseded": len(entries)-len(current), "scope": "research encounter observations only"}

    def representation_snapshot(self, cutoff, *, through_revision=None):
        """Encode only valid journal observations from an authorized research encounter."""
        from . import postgres_store
        from .twin_forecast import egfr_series
        from .twin_multidisease import INDICATORS, indicator_series
        from ai.digital_twin.encoders import LinkedInput, encode_encounter

        if not isinstance(cutoff, datetime) or cutoff.utcoffset() is None:
            raise ValueError("invalid cutoff")
        at = cutoff.astimezone(timezone.utc)
        with postgres_store.workspace_transaction(False, self.patient) as conn:
            self._actor(conn, False)
            entries = self._entries(conn, at, through_revision)
            if through_revision is not None and len(entries) != through_revision:
                raise ValueError("revision unavailable at cutoff")
        current = {(row.source, row.reference): (row, accepted) for row, accepted in entries}
        fields = ("egfr", *INDICATORS)
        by_field = {field: [] for field in fields}
        for row, accepted in current.values():
            if row.value is None or row.indicator.value not in by_field:
                continue
            point = VitalSign(row.indicator, row.value, row.unit, row.measured,
                              source=row.source, recorded_at=row.recorded)
            valid = (egfr_series([point]) if row.indicator.value == "egfr"
                     else indicator_series([point], row.indicator.value))
            if valid:
                by_field[row.indicator.value].append((row, accepted))
        selected = {}
        for field, readings in by_field.items():
            if readings:
                latest = max(row.measured.astimezone(timezone.utc).date() for row, _ in readings)
                same_day = [(row, accepted) for row, accepted in readings
                            if row.measured.astimezone(timezone.utc).date() == latest]
                if len(same_day) == 1:
                    selected[field] = same_day[0]
        inputs = {}
        if selected:
            rows = list(selected.values())
            inputs["tabular"] = LinkedInput(
                self.patient, self.encounter, "research_journal", f"revision:{len(entries)}",
                max(row.measured for row, _ in rows), max(accepted for _, accepted in rows),
                {field: selected[field][0].value if field in selected else None for field in fields})
        egfr = by_field["egfr"]
        if len(egfr) >= 2 and len({row.measured.astimezone(timezone.utc).date()
                                   for row, _ in egfr}) == len(egfr):
            ordered = sorted(egfr, key=lambda pair: pair[0].measured)
            first, last = ordered[0][0], ordered[-1][0]
            inputs["longitudinal"] = LinkedInput(
                self.patient, self.encounter, "research_journal", f"revision:{len(entries)}",
                last.measured, max(accepted for _, accepted in ordered),
                [float(len(ordered)), (last.measured-first.measured).total_seconds()/86400,
                 float(last.value)])
        output = encode_encounter(self.patient, self.encounter, at, inputs,
                                  tabular_fields=fields, authorize=lambda p, e: (p, e) ==
                                  (self.patient, self.encounter))
        return {**output, "revision": len(entries), "scope": "research journal representation only"}

    def append(self, row: Revision, *, expected: int, request_id=None, audit=None) -> int:
        from sqlalchemy import text
        from . import postgres_store
        if type(expected) is not int or expected < 0 or not isinstance(row, Revision):
            raise ValueError("invalid revision")
        if (row.patient, row.encounter) != (self.patient, self.encounter):
            raise ValueError("scope mismatch")
        # Revalidate even if an internal caller used model_copy(update=...).
        row = Revision.model_validate(row.model_dump())
        with postgres_store.workspace_transaction(True, self.patient) as conn:
            actor = self._actor(conn, True)
            if request_id is not None:
                prior = conn.execute(text("""
                    SELECT revision,payload FROM medtwin_twin_revisions
                    WHERE patient_id=:p AND encounter=:e AND username=:user AND request_id=:key"""),
                    dict(p=self.patient, e=self.encounter, user=actor, key=str(request_id))).first()
                if prior is not None:
                    if prior.revision != expected + 1 or Revision.model_validate_json(prior.payload) != row:
                        raise ValueError("conflicting request")
                    if audit:
                        audit(conn)
                    return prior.revision
            now = (conn.execute(text("SELECT clock_timestamp()")).scalar_one()
                   if conn.dialect.name == "postgresql" else datetime.now(timezone.utc))
            if row.recorded.astimezone(timezone.utc) > now:
                raise ValueError("future revision")
            history = self._rows(conn, now)
            if expected != len(history):
                raise ValueError("stale revision")
            previous = next((r for r in reversed(history)
                             if (r.source, r.reference) == (row.source, row.reference)), None)
            if previous is not None:
                if (previous.indicator != row.indicator
                        or (previous.value == row.value and previous.unit == row.unit
                            and previous.measured.astimezone(timezone.utc) == row.measured.astimezone(timezone.utc))
                        or previous.recorded.astimezone(timezone.utc) >= row.recorded.astimezone(timezone.utc)):
                    raise ValueError("duplicate or conflicting revision")
            if row.value is None and (previous is None or previous.value is None):
                raise ValueError("no measurement to withdraw")
            if row.value is not None and (previous is None or previous.value is None):
                # Preserve the ability to replay every accepted stream at the simulation limit.
                active = {(r.source, r.reference): r.value is not None for r in history
                          if r.indicator == row.indicator}
                if sum(active.values()) >= 1000:
                    raise ValueError("measurement capacity reached")
            conn.execute(text("""
                INSERT INTO medtwin_twin_revisions
                (patient_id,encounter,revision,accepted_at,username,payload,request_id)
                VALUES (:p,:e,:r,:at,:user,:payload,:key)"""),
                dict(p=self.patient, e=self.encounter, r=expected+1, at=now,
                     user=actor, payload=row.model_dump_json(), key=str(request_id) if request_id else None))
            if audit:
                audit(conn)
            return expected+1

    def snapshot(self, cutoff, settings, *, through_revision=None):
        revision, results = self.snapshot_many(cutoff, [settings], through_revision=through_revision)
        return revision, results[0]

    def snapshot_many(self, cutoff, settings, *, through_revision=None, include_provenance=False):
        from . import postgres_store
        if not isinstance(cutoff, datetime) or cutoff.utcoffset() is None:
            raise ValueError("invalid cutoff")
        if not 1 <= len(settings) <= 6:
            raise ValueError("invalid scenario count")
        cutoff = cutoff.astimezone(timezone.utc)
        with postgres_store.workspace_transaction(False, self.patient) as conn:
            self._actor(conn, False)
            entries = self._entries(conn, cutoff, through_revision)
            rows = [row for row, _ in entries]
            if through_revision is not None and len(rows) != through_revision:
                raise ValueError("revision unavailable at cutoff")
        results = [replay(self.patient, self.encounter, cutoff, item,
                        authorize=lambda p, e: (p, e) == (self.patient, self.encounter),
                        load=lambda *_: rows) for item in settings]
        if include_provenance:
            from .twin_provenance import journal_receipt
            from .twin_simulation import VERSION
            return len(rows), results, journal_receipt(self.patient, self.encounter, cutoff, entries, settings, VERSION)
        return len(rows), results
