"""Audit in-memory development partitions and report aggregate evidence only."""

from dataclasses import dataclass
from datetime import datetime
import math
import re


@dataclass(frozen=True)
class Record:
    subject: str
    encounter: str
    source_sha256: str
    observed: datetime
    available: datetime
    label: int
    measurements: dict[str, float | None]


def audit_partitions(partitions, cutoffs, limits, *, chronological=False):
    """Check supplied identifiers, chronology and measurement semantics without logging rows.

    Subjects and encounters must be canonical identities supplied by the caller.
    The audit cannot establish that the caller identified all aliases.
    """
    if len(partitions) < 2 or set(partitions) != set(cutoffs) or not limits:
        raise ValueError("Incomplete partition configuration")
    for key, (lower, upper) in limits.items():
        if not isinstance(key, str) or not key or not math.isfinite(lower) or not math.isfinite(upper) or lower > upper:
            raise ValueError("Invalid feature limits")
    subjects, encounters, sources = {}, {}, {}
    summary = {}
    previous_end = None
    for name, records in partitions.items():
        cutoff = cutoffs[name]
        if not isinstance(cutoff, datetime) or cutoff.utcoffset() is None:
            raise ValueError("Cutoff must specify an offset")
        first, last = None, None
        missing = dict.fromkeys(limits, 0)
        counts = [0, 0]
        seen = set()
        for record in records:
            for identity, owners in ((record.subject, subjects), (record.encounter, encounters),
                                     (record.source_sha256, sources)):
                if not isinstance(identity, str) or not identity or identity.strip() != identity:
                    raise ValueError("Missing or invalid evidence identity")
                if owners.setdefault(identity, name) != name:
                    raise ValueError("Cross-partition identity or content overlap")
            if not re.fullmatch(r"[a-f0-9]{64}", record.source_sha256):
                raise ValueError("Invalid source digest")
            if record.source_sha256 in seen:
                raise ValueError("Duplicate source content")
            seen.add(record.source_sha256)
            for timestamp in (record.observed, record.available):
                if not isinstance(timestamp, datetime) or timestamp.utcoffset() is None:
                    raise ValueError("Evidence timestamps must specify an offset")
            if not record.observed <= record.available <= cutoff:
                raise ValueError("Measurement unavailable at cutoff")
            first = record.observed if first is None else min(first, record.observed)
            last = record.available if last is None else max(last, record.available)
            if type(record.label) is not int or record.label not in (0, 1):
                raise ValueError("Invalid binary label")
            counts[record.label] += 1
            if set(record.measurements) != set(limits):
                raise ValueError("Incomplete feature contract")
            for feature, value in record.measurements.items():
                if value is None:
                    missing[feature] += 1
                elif type(value) not in (int, float) or not limits[feature][0] <= value <= limits[feature][1]:
                    raise ValueError("Invalid measurement")
        if not all(counts):
            raise ValueError("Partition must contain both classes")
        if chronological and previous_end is not None and first <= previous_end:
            raise ValueError("Temporal partition overlap")
        previous_end = last
        summary[name] = {"negatives": counts[0], "positives": counts[1], "missing": missing}
    return {"partitions": summary, "checked": ["supplied_subject", "supplied_encounter", "exact_source_digest",
                                               "availability", "label", "feature_bounds"],
            "chronological": chronological, "independent_validation": False}
