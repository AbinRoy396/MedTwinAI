"""Audit in-memory development partitions and report aggregate evidence only."""

from dataclasses import dataclass
from datetime import datetime
import math
import re
import numpy as np


@dataclass(frozen=True)
class Record:
    subject: str
    encounter: str
    source_sha256: str
    observed: datetime
    available: datetime
    label: int
    measurements: dict[str, float | None]
    acquisition: str | None = None
    image_signature: int | None = None
    signal_signature: int | None = None


def image_signature(pixels):
    """64-bit directional grayscale fingerprint for local suspicion screening."""
    array = np.asarray(pixels)
    if array.ndim != 2 or min(array.shape) < 9 or array.dtype.kind not in "fiu" or not np.isfinite(array).all():
        raise ValueError("Invalid image screening input")
    grid = array[np.ix_(np.linspace(0, array.shape[0]-1, 8).astype(int),
                        np.linspace(0, array.shape[1]-1, 9).astype(int))]
    return int.from_bytes(np.packbits(grid[:, 1:] > grid[:, :-1]).tobytes(), "big")


def signal_signature(waveform):
    """64-bit gain-invariant slope sketch; similarity is not subject identity."""
    array = np.asarray(waveform)
    if (array.ndim != 2 or not 1 <= array.shape[0] <= 12 or array.shape[1] < 128
            or array.dtype.kind not in "fiu" or not np.isfinite(array).all()
            or np.any(np.ptp(array, axis=1) == 0)):
        raise ValueError("Invalid signal screening input")
    normalized = (array - np.mean(array, axis=1, keepdims=True)) / np.std(array, axis=1, keepdims=True)
    sketch = np.mean(normalized, axis=0)
    positions = np.linspace(0, sketch.size-1, 65).astype(int)
    return int.from_bytes(np.packbits(sketch[positions[1:]] > sketch[positions[:-1]]).tobytes(), "big")


def canonical_identity(value, aliases):
    seen = set()
    while value in aliases:
        if value in seen:
            raise ValueError("Cyclic identity aliases")
        seen.add(value)
        value = aliases[value]
    return value


def valid_aliases(aliases):
    if (not isinstance(aliases, dict) or any(not isinstance(k, str) or not k or
            not isinstance(v, str) or not v or k.strip() != k or v.strip() != v
            for k, v in aliases.items())):
        raise ValueError("Invalid identity alias mapping")
    for key in aliases:
        canonical_identity(key, aliases)


def audit_partitions(partitions, cutoffs, limits, *, chronological=False,
                     aliases=None, encounter_aliases=None, acquisition_aliases=None,
                     block_suspects=True):
    """Check supplied identifiers, chronology and measurement semantics without logging rows.

    Subjects and encounters must be canonical identities supplied by the caller.
    The audit cannot establish that the caller identified all aliases.
    """
    if len(partitions) < 2 or set(partitions) != set(cutoffs) or not limits:
        raise ValueError("Incomplete partition configuration")
    for key, (lower, upper) in limits.items():
        if not isinstance(key, str) or not key or not math.isfinite(lower) or not math.isfinite(upper) or lower > upper:
            raise ValueError("Invalid feature limits")
    aliases = {} if aliases is None else aliases
    encounter_aliases = {} if encounter_aliases is None else encounter_aliases
    acquisition_aliases = {} if acquisition_aliases is None else acquisition_aliases
    for mapping in (aliases, encounter_aliases, acquisition_aliases):
        valid_aliases(mapping)
    subjects, encounters, sources, acquisitions = {}, {}, {}, {}
    signatures = {"image": [], "signal": []}
    suspects = {"image": 0, "signal": 0}
    observation_labels = {}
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
            if type(record.subject) is not str or not record.subject or record.subject.strip() != record.subject:
                raise ValueError("Missing or invalid evidence identity")
            subject = canonical_identity(record.subject, aliases)
            if type(record.encounter) is not str or not record.encounter or record.encounter.strip() != record.encounter:
                raise ValueError("Missing or invalid evidence identity")
            encounter = canonical_identity(record.encounter, encounter_aliases)
            for identity, owners in ((subject, subjects), (encounter, encounters),
                                     (record.source_sha256, sources)):
                if not isinstance(identity, str) or not identity or identity.strip() != identity:
                    raise ValueError("Missing or invalid evidence identity")
                if owners.setdefault(identity, name) != name:
                    raise ValueError("Cross-partition identity or content overlap")
            owner = observation_labels.setdefault((subject, encounter, record.observed), record.label)
            if owner != record.label:
                raise ValueError("Conflicting duplicate labels")
            if encounter in encounters and encounters[encounter] == name:
                assigned = acquisitions.setdefault(("encounter", encounter), subject)
                if assigned != subject:
                    raise ValueError("Conflicting encounter subject assignment")
            if record.acquisition is not None:
                if (type(record.acquisition) is not str or not record.acquisition
                        or record.acquisition.strip() != record.acquisition):
                    raise ValueError("Invalid acquisition identity")
                acquisition = canonical_identity(record.acquisition, acquisition_aliases)
                if acquisitions.setdefault(("acquisition", acquisition), name) != name:
                    raise ValueError("Cross-partition acquisition overlap")
            for modality, signature in (("image", record.image_signature),
                                        ("signal", record.signal_signature)):
                if signature is None:
                    continue
                if type(signature) is not int or not 0 <= signature < 2**64:
                    raise ValueError("Invalid similarity signature")
                matches = sum(other != name and (signature ^ fingerprint).bit_count() <= 2
                              for other, fingerprint in signatures[modality])
                suspects[modality] += matches
                signatures[modality].append((name, signature))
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
    if block_suspects and any(suspects.values()):
        raise ValueError("Suspected cross-partition image or signal duplicate requires adjudication")
    return {"partitions": summary, "checked": ["supplied_subject", "supplied_encounter", "exact_source_digest",
                                               "availability", "label", "feature_bounds"],
            "chronological": chronological, "suspected_cross_partition": suspects,
            "identity_aliases_supplied": {"subject": bool(aliases),
                                          "encounter": bool(encounter_aliases),
                                          "acquisition": bool(acquisition_aliases)},
            "independent_validation": False}
