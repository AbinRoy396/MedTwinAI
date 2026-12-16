"""Offline preflight only. No execution path can authorize clinical deployment."""

import hashlib
import json
import math
import re
from datetime import datetime

MODALITIES = {"structured", "lab", "ecg", "image", "medication"}
REQUIRED = {
    "ecg": {"ecg"},
    "fusion": {"structured", "ecg", "image"},
    "adr": {"medication"},
    "ddi": {"medication"},
    "response": {"medication"},
    "pneumonia": {"structured", "image"},
    "stroke": {"structured"},
    "sepsis": {"structured"},
}


def digest(value):
    return hashlib.sha256(
        json.dumps(
            value, sort_keys=True, allow_nan=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def timestamp(raw):
    value = datetime.fromisoformat(raw)
    if value.tzinfo is None:
        raise ValueError("Timezone required")
    return value


def preflight(task, records, protocol):
    """Validate private episode envelopes. Return aligned references, never outcome features."""
    if task not in REQUIRED or not records or not isinstance(protocol, dict):
        raise ValueError("Unknown task or empty cohort")
    for k in ("access_receipt", "protocol", "source", "split_manifest"):
        if not re.fullmatch("[0-9a-f]{64}", protocol.get(k, "")):
            raise ValueError("Missing provenance")
    window = protocol["lookback_hours"]
    horizon = protocol["horizon_hours"]
    if any(type(v) is not int or v <= 0 for v in (window, horizon)):
        raise ValueError("Invalid observation window")
    seen, split, episodes, aligned = {}, {}, set(), []
    for row in records:
        subject, visit, part = row["subject"], row["encounter"], row["partition"]
        if (
            not subject
            or not visit
            or part not in {"train", "development", "test"}
            or (subject, visit) in episodes
        ):
            raise ValueError("Invalid episode")
        episodes.add((subject, visit))
        if split.setdefault(subject, part) != part:
            raise ValueError("Patient overlap")
        index = timestamp(row["index"])
        outcome = row["outcome"]
        if (
            outcome.get("adjudicated") is not True
            or outcome.get("source") != "independent"
            or not outcome.get("reference")
            or outcome.get("subject") != subject
            or outcome.get("encounter") != visit
            or type(outcome.get("positive")) is not bool
        ):
            raise ValueError("Unverified outcome")
        delay = (timestamp(outcome["at"]) - index).total_seconds() / 3600
        if (outcome["positive"] and not 0 < delay <= horizon) or (
            not outcome["positive"] and delay < horizon
        ):
            raise ValueError("Outcome window or follow-up incomplete")
        inputs = {}
        drugs = set()
        for item in row["observations"]:
            kind = item["modality"]
            age = (index - timestamp(item["available"])).total_seconds() / 3600
            if (
                kind not in MODALITIES
                or item["subject"] != subject
                or item["encounter"] != visit
                or not 0 <= age <= window
                or timestamp(item["at"]) > timestamp(item["available"])
                or (index - timestamp(item["at"])).total_seconds() > 3600 * window
            ):
                raise ValueError("Unlinked or out-of-window data")
            h = item["sha256"]
            if not re.fullmatch("[0-9a-f]{64}", h) or seen.setdefault(h, part) != part:
                raise ValueError("Invalid or overlapping payload")
            if kind == "medication":
                if (
                    type(item.get("dose")) not in (int, float)
                    or not math.isfinite(item["dose"])
                    or item["dose"] <= 0
                    or item.get("concurrent_review") is not True
                ):
                    raise ValueError("Invalid dose or medication review")
                if not all(
                    item.get(k)
                    for k in (
                        "drug",
                        "dose",
                        "unit",
                        "route",
                        "context",
                        "concurrent_review",
                    )
                ):
                    raise ValueError("Incomplete medication exposure")
                if not timestamp(item["at"]) <= index < timestamp(item["end"]):
                    raise ValueError("No concurrent exposure")
                drugs.add(item["drug"])
            inputs.setdefault(kind, []).append((age, h))
        if not REQUIRED[task] <= inputs.keys() or (task == "ddi" and len(drugs) < 2):
            raise ValueError("Required modality or exposure absent")
        aligned.append(
            {
                "partition": part,
                "mask": {k: k in inputs for k in sorted(MODALITIES)},
                "inputs": {k: sorted(v) for k, v in inputs.items()},
            }
        )
    if (
        set(split.values()) != {"train", "development", "test"}
        or digest(split) != protocol["split_manifest"]
    ):
        raise ValueError("Split manifest mismatch")
    return aligned


def decision(record):
    """Require an independently reviewed package before even considering promotion."""
    checks = (
        "intended_use",
        "dataset",
        "artifact",
        "locked_protocol",
        "independent_test",
        "statistical_review",
        "clinical_review",
        "safety_review",
        "privacy_review",
        "regulatory_review",
        "organizational_authorization",
        "rollback_test",
    )
    missing = [
        key
        for key in checks
        if not isinstance(record.get(key), str)
        or not re.fullmatch("[a-f0-9]{64}", record[key])
    ]
    return {
        "clinical_deployment": False,
        "diagnostic_approval": False,
        "decision": "hold"
        if missing or record.get("status") != "PASS"
        else "manual_verification_only",
        "missing": missing,
    }
