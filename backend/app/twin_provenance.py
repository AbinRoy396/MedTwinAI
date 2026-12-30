"""Versioned fingerprints of committed research journal inputs."""

from datetime import timezone
from hashlib import sha256
import json

VERSION = "research-journal/1"


def digest(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(encoded.encode("utf-8")).hexdigest()


def journal_receipt(patient, encounter, cutoff, entries, settings, method_version):
    """Hash ordered committed history and the exact simulation configuration."""
    events = []
    previous = {}
    for revision, (row, accepted_at) in enumerate(entries, 1):
        if (row.patient, row.encounter) != (patient, encounter):
            raise ValueError("scope mismatch")
        key = (row.source, row.reference)
        payload = row.model_dump(mode="json")
        for field in ("measured", "recorded"):
            payload[field] = getattr(row, field).astimezone(timezone.utc).isoformat()
        parent = previous.get(key)
        if parent is not None and (row.indicator != parent[1].indicator or row.recorded <= parent[1].recorded):
            raise ValueError("conflicting revision lineage")
        if row.value is None and (parent is None or parent[1].value is None):
            raise ValueError("invalid withdrawal lineage")
        events.append(digest({"revision": revision, "supersedes": parent[0] if parent else None,
                              "accepted_at": accepted_at.isoformat(), "observation": payload}))
        previous[key] = (revision, row)
    return {
        "schema_version": VERSION,
        "journal_sha256": digest({"patient": patient, "encounter": encounter, "events": events}),
        "configuration_sha256": digest({"method": method_version, "cutoff": cutoff.isoformat(),
                                        "settings": [item.model_dump(mode="json") for item in settings]}),
        "revision_count": len(events),
        "scope": "committed journal records",
    }
