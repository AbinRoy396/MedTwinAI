"""Offline guard. The custodian must independently verify and protect the ledger."""
import json
import os
import re
from pathlib import Path


def reserve(ledger: Path, frozen, observed, development, confirmation):
    """Consume one whole cohort before opening outcomes, including failed runs.

    Use canonical cross-site patient keys and include all prior exposed subjects
    in development. Inputs and authorization come from a trusted custodian.
    """
    required = {"cohort", "weights", "preprocessing", "thresholds", "endpoint",
                "metrics", "subgroups", "authorization", "code"}
    if (set(frozen) != required or frozen != observed or
            not all(isinstance(v, str) and re.fullmatch("[a-f0-9]{64}", v)
                    for v in frozen.values())):
        raise ValueError("incomplete or altered protocol")
    if not all(isinstance(s, (set, frozenset)) and s and
               all(type(k) is str and k.strip() == k and k for k in s)
               for s in (development, confirmation)):
        raise ValueError("missing canonical keys")
    if development & confirmation:
        raise ValueError("exposed cohort")
    with (ledger / (frozen["cohort"] + ".json")).open("x", encoding="utf8") as out:
        json.dump(dict(protocol=frozen, subjects=len(confirmation)), out, sort_keys=True)
        out.flush()
        os.fsync(out.fileno())
