"""Pure reconstruction from a trusted, committed history projection."""

from collections import defaultdict
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timedelta, timezone
from itertools import combinations
import math
from typing import Iterable, Mapping
from uuid import UUID

from ai.ehr.document_findings import LABS

from .document_review import clinical_time, fingerprint

MEASUREMENT_UNITS = {code: frozenset(units) for code, units in LABS.values()}
UNKNOWN_CONTEXT = {"unknown", "not_recorded", "unspecified", "missing", "none", "n/a", "not applicable"}


class StateInputError(ValueError):
    """Stable error code for a malformed or mixed-scope input snapshot."""


@dataclass(frozen=True)
class ClinicalDate:
    precision: str
    value: str


@dataclass(frozen=True)
class MeasurementContext:
    specimen: str | None = None
    collection_timing: str | None = None
    method: str | None = None

    def components(self) -> tuple[str | None, ...]:
        return self.specimen, self.collection_timing, self.method


@dataclass(frozen=True)
class Measurement:
    value: int | float | None
    unit: str | None
    effective: ClinicalDate | None
    context: MeasurementContext = MeasurementContext()


@dataclass(frozen=True)
class Observation:
    event_id: str
    receipt_id: str
    code: str
    measurement: Measurement
    original: Measurement | None
    corrected: Measurement | None
    document_id: str
    candidate_id: str
    review_id: str
    reviewer_id: str
    run_id: str
    anchors: tuple[tuple[int, str], ...]
    published_at: str
    revision: int
    corrects_event_id: str | None
    superseded_by: str | None
    correction_status: str
    quality_flags: tuple[str, ...]
    parser_version: str
    issues: tuple[str, ...] = ()
    verification_status: str = "clinician_verified"


@dataclass(frozen=True)
class LongitudinalState:
    patient_id: str
    snapshot_id: str
    timeline: tuple[Observation, ...]
    active: tuple[Observation, ...]
    latest: tuple[tuple[str, Observation], ...]
    series: tuple[tuple[str, str, tuple[Observation, ...]], ...]
    missing_measurements: tuple[str, ...]
    withheld_latest: tuple[str, ...]
    unsupported: tuple[Observation, ...]
    source: str = "committed_clinician_verified_measurements"


def _identity(value: object) -> str:
    try:
        if isinstance(value, str) and str(UUID(value)) == value:
            return value
    except ValueError:
        pass
    raise StateInputError("invalid_clinical_identity")


def _time(effective: ClinicalDate | None):
    return clinical_time(asdict(effective)) if effective is not None else None


def _measurement(raw: Mapping | None) -> Measurement | None:
    if raw is None:
        return None
    effective = raw.get("effective")
    try:
        date = ClinicalDate(**effective) if clinical_time(effective) is not None else None
    except ValueError:
        date = None
    value, unit = raw.get("value"), raw.get("unit")
    if type(value) is float and value.is_integer():
        value = int(value)
    context = raw.get("context")
    context = context if isinstance(context, Mapping) else {}
    labels = []
    for name in ("specimen", "collection_timing", "method"):
        label = context.get(name)
        labels.append(label if isinstance(label, str) and label.strip()
                      and label.strip().casefold() not in UNKNOWN_CONTEXT else None)
    return Measurement(value if type(value) in (int, float) and abs(value) <= 1e30 and math.isfinite(value) else None,
                       unit if isinstance(unit, str) else None, date, MeasurementContext(*labels))


def _observation(row: Mapping) -> Observation:
    try:
        event_id = _identity(row["event_id"])
        if _identity(row["receipt_id"]) != event_id:
            raise StateInputError("invalid_publication_receipt")
        required_text = (row["reviewer_id"], row["parser_version"], row["code"])
        if not all(isinstance(item, str) and item.strip() for item in required_text):
            raise StateInputError("invalid_provenance")
        anchors = tuple((item["page"], _identity(item["anchor_id"])) for item in row["source_anchors"])
        if not anchors or any(type(page) is not int or page < 1 for page, _ in anchors):
            raise StateInputError("invalid_provenance")
        if type(row["event_revision"]) is not int or row["event_revision"] < 1:
            raise StateInputError("invalid_clinical_identity")
        published_at = row["published_at"]
        if clinical_time({"precision": "instant", "value": published_at}) is None:
            raise StateInputError("invalid_publication_receipt")
        finding = _measurement(row["finding"]) or Measurement(None, None, None)
        code = row["code"]
        issues = []
        if code not in MEASUREMENT_UNITS:
            issues.append("unsupported_measurement")
        elif finding.unit not in MEASUREMENT_UNITS[code]:
            issues.append("missing_unit" if finding.unit is None else "unsupported_unit")
        if finding.value is None:
            issues.append("missing_value")
        if finding.effective is None:
            issues.append("missing_clinical_date")
        return Observation(
            event_id, row["receipt_id"], code, finding, _measurement(row["original"]),
            _measurement(row["corrected"]), *(_identity(row[key]) for key in
                                              ("document_id", "candidate_id", "review_id")),
            row["reviewer_id"], _identity(row["run_id"]), anchors, published_at, row["event_revision"],
            _identity(row["corrects_event_id"]) if row["corrects_event_id"] is not None else None,
            _identity(row["superseded_by"]) if row["superseded_by"] is not None else None,
            row["correction_status"], tuple(sorted(set(row["quality_flags"]))), row["parser_version"], tuple(issues),
        )
    except StateInputError:
        raise
    except (KeyError, TypeError, ValueError, AttributeError):
        raise StateInputError("invalid_observation") from None


def _order(row: Observation):
    time = _time(row.measurement.effective)
    if isinstance(time, datetime):
        key = time.astimezone(timezone.utc)
    elif time is not None:
        key = datetime.combine(time, datetime.min.time(), timezone.utc)
    else:
        key = datetime.max.replace(tzinfo=timezone.utc)
    return time is None, key, row.event_id


def _lineage(events: dict[str, Observation]) -> tuple[set[str], set[str]]:
    resolved, superseded = set(), set()
    children = defaultdict(set)
    for row in events.values():
        if row.corrects_event_id:
            children[row.corrects_event_id].add(row.event_id)
        if row.superseded_by:
            superseded.add(row.event_id)
    superseded.update(children)

    for row in sorted(events.values(), key=lambda item: (item.revision, item.event_id)):
        if row.correction_status == "root" and row.revision == 1 and row.corrects_event_id is None:
            resolved.add(row.event_id)
        elif row.correction_status == "linked" and row.corrects_event_id in resolved:
            parent = events[row.corrects_event_id]
            if (parent.code == row.code and parent.revision + 1 == row.revision
                    and parent.superseded_by == row.event_id and children[parent.event_id] == {row.event_id}):
                resolved.add(row.event_id)
    return resolved, superseded


def _conflicts(rows: Iterable[Observation]) -> dict[str, str]:
    by_time = defaultdict(list)
    for row in rows:
        when = _time(row.measurement.effective)
        if when is not None:
            by_time[row.code, when].append(row)
    issues = {}
    for (code, when), matching in by_time.items():
        for first, second in combinations(matching, 2):
            if not _possibly_same_context(first, second):
                continue
            a, b = first.measurement, second.measurement
            reason = ("duplicate_measurement" if (a.value, a.unit) == (b.value, b.unit)
                      else "conflicting_measurements")
            for row in (first, second):
                previous = issues.get(row.event_id)
                if previous is None or previous == "duplicate_measurement":
                    issues[row.event_id] = reason
        if isinstance(when, datetime):
            day = when.astimezone(timezone.utc).date()
            for offset in (-1, 0, 1):
                ordinal = day.toordinal() + offset
                if not 1 <= ordinal <= datetime.max.date().toordinal():
                    continue
                same_day = by_time.get((code, day + timedelta(days=offset)), ())
                for first in matching:
                    for second in same_day:
                        if _possibly_same_context(first, second):
                            issues[first.event_id] = issues[second.event_id] = "ambiguous_date_overlap"
    return issues


def _possibly_same_context(first: Observation, second: Observation) -> bool:
    return all(a is None or b is None or a == b
               for a, b in zip(first.measurement.context.components(), second.measurement.context.components()))


def build_longitudinal_state(
    patient_id: str, projected: Iterable[Mapping], *, eligible_event_ids: Iterable[str],
) -> LongitudinalState:
    """Build an immutable state. Eligibility IDs must come from the same trusted snapshot."""
    if not isinstance(patient_id, str) or not patient_id.strip():
        raise StateInputError("invalid_patient_scope")
    eligible = {_identity(value) for value in eligible_event_ids}
    events = {}
    reviews = {}
    for row in projected:
        if not isinstance(row, Mapping):
            raise StateInputError("invalid_observation")
        if row.get("patient_id") != patient_id:
            raise StateInputError("patient_scope_mismatch")
        if (row.get("verification_status"), row.get("receipt_status"), row.get("publication_status")) != (
            "clinician_verified", "committed", "published",
        ):
            continue
        observation = _observation(row)
        previous = events.setdefault(observation.event_id, observation)
        if previous != observation or reviews.setdefault(observation.review_id, observation.event_id) != observation.event_id:
            raise StateInputError("conflicting_clinical_identity")
    if not eligible <= events.keys():
        raise StateInputError("incomplete_eligible_snapshot")
    resolved, superseded = _lineage(events)
    conflicts = _conflicts(row for row in events.values()
                           if row.event_id not in superseded and row.event_id in resolved)
    timeline, active = [], []
    for row in sorted(events.values(), key=_order):
        issues = list(row.issues)
        if row.event_id not in resolved:
            issues.append("unresolved_correction")
        if row.event_id in superseded and (
            row.superseded_by not in resolved or events[row.superseded_by].corrects_event_id != row.event_id
        ):
            issues.append("unresolved_successor")
        if row.event_id in conflicts:
            issues.append(conflicts[row.event_id])
        if row.event_id not in eligible and row.event_id not in superseded:
            issues.append("not_currently_eligible")
        row = replace(row, issues=tuple(issues))
        timeline.append(row)
        if not issues and row.event_id not in superseded:
            active.append(row)

    latest, series = {}, defaultdict(list)
    for row in active:
        latest[row.code] = row
        series[row.code, row.measurement.unit].append(row)
    withheld = set()
    for row in active:
        current = latest[row.code]
        if row.event_id != current.event_id and _order(row)[:2] == _order(current)[:2]:
            withheld.add(row.code)
    for row in timeline:
        current = latest.get(row.code)
        if (current is not None and row.issues
                and (row.event_id not in superseded or "unresolved_successor" in row.issues)
                and _order(row)[:2] >= _order(current)[:2]):
            withheld.add(row.code)
    history, current = tuple(timeline), tuple(active)
    evidence = [asdict(row) for row in history]
    for entry in evidence:
        for name in ("measurement", "original", "corrected"):
            if entry[name] is not None and not any(entry[name]["context"].values()):
                del entry[name]["context"]
    state_key = fingerprint({
        "version": 1, "patient": patient_id, "timeline": evidence,
        "active": [row.event_id for row in current],
    })
    return LongitudinalState(
        patient_id, state_key, history, current,
        tuple((code, row) for code, row in sorted(latest.items()) if code not in withheld),
        tuple((code, unit, tuple(rows)) for (code, unit), rows in sorted(series.items())),
        tuple(sorted(MEASUREMENT_UNITS.keys() - latest.keys() | withheld)), tuple(sorted(withheld)),
        tuple(row for row in history if row.issues),
    )
