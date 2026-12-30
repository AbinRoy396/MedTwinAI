"""Cross-check tracked V5 claims without reading model binaries or patient rows."""

from collections import Counter
import json
from pathlib import Path

from ai.served_contracts import SERVED, contract
from scripts import v5_completion, v5_evidence, v5_protocol_audit


ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


def check_bundle(models, pinned, candidates, protocol, checklist, completion):
    if ([row["id"] for row in models] != list(range(1, 29)) or
            len(pinned) != 28 or len(candidates) != 28 or
            len({row["name"] for row in candidates}) != 28):
        raise ValueError("Original or candidate inventory mismatch")
    for original, verified in zip(models, pinned, strict=True):
        if (original["id"], original["name"], original["sha256"]) != (
                verified["id"], verified["name"], verified["sha256"]) or verified["status"] != "verified":
            raise ValueError("Original digest evidence mismatch")
        if original["accepted"] is not False or original["clinical"] is not False:
            raise ValueError("Unsupported original promotion")
    independent = Counter(row["independent"] for row in models)
    if independent != {"FAIL": 14, "BLOCKED": 14}:
        raise ValueError("Independent classification changed without evidence")
    if ({row["id"] for row in models if row["operational_classification"] == "application-supported"}
            != set(SERVED.values())):
        raise ValueError("Served availability mismatch")
    indexed = {row["name"]: row for row in candidates}
    rows = {row["name"]: row for row in protocol["candidates"]}
    if set(indexed) != set(rows) or protocol["originals_verified"] != 28 or protocol["candidate_entries"] != 28:
        raise ValueError("Protocol inventory mismatch")
    for name, historical in indexed.items():
        audited = rows[name]
        for field in ("receipt", "training"):
            reference = historical.get(field)
            if reference is None:
                continue  # Missing historical training lineage remains explicit.
            if type(reference) is not str:
                raise ValueError("Candidate evidence reference missing or unsafe")
            location = (ROOT / reference).resolve()
            if not location.is_relative_to(ROOT) or not location.is_file():
                raise ValueError("Candidate evidence reference missing or unsafe")
        if (historical["artifact_sha256"] != audited["artifact_sha256"] or
                historical["parents"] != audited["parents"] or
                historical["decision"] != audited["decision"] or
                historical["clinical"] is not False or historical["served"] is not False or
                audited["clinical"] is not False or audited["independent_validation"] is not False):
            raise ValueError("Candidate lineage or promotion mismatch")
    items = {item["item"]: item for item in checklist["items"]}
    work = {item["id"]: item for item in completion["work"]}
    if (len(work) != 67 or len(items) < 6 or not set(items) <= set(work) or
            not {"api", "training", "consistency", "candidates", "leakage", "state"} <= set(items)):
        raise ValueError("Completion groups mismatch")
    for name, item in items.items():
        tracked = work[name]
        ids = [row["id"] for row in item["original_ids"]]
        if not set(ids) <= set(tracked["phases"]) or item["category"] != tracked["category"]:
            raise ValueError("Completion phase lineage mismatch")
        if item["category"] == "A":
            complete = item["current_status"] in {"COMPLETED", "ENGINEERING_COMPLETE"}
            tracked_records = {record["phase"]: record for record in tracked["records"]}
            if (complete != all(row["current"] == "ENGINEERING_COMPLETE"
                                for row in item["original_ids"]) or
                    complete and set(ids) == set(tracked["phases"]) and
                    tracked["next_action"] is not None or any(
                    (row["current"] == "ENGINEERING_COMPLETE") !=
                    (tracked_records[row["id"]]["status"] == "ENGINEERING_COMPLETE")
                    for row in item["original_ids"])):
                raise ValueError("Unsupported engineering completion claim")
    phases = [record["phase"] for item in work.values() for record in item["records"]]
    if len(phases) != 150 or len(set(phases)) != 150:
        raise ValueError("Historical phase coverage mismatch")
    counts = completion["scope_counts"]["all"]
    if (counts["total"] != 67 or counts["completed"] + counts["open"] != 67 or
            counts["completed"] != sum(item["next_action"] is None for item in work.values()) or
            sum(completion["after"].values()) != 150):
        raise ValueError("Completion counts mismatch")
    return dict(originals=28, independent=dict(independent), candidates=28,
                groups=67, closed=counts["completed"], open=counts["open"],
                clinical_approval=False)


def check():
    models = read("ai/evaluation/v5/model_registry.json")
    pinned = read("ai/evaluation/v5/original_artifact_recheck.json")
    candidates = read("ai/evaluation/v5/candidate_registry.json")
    protocol = read("ai/evaluation/v5/protocol_matrix.json")
    checklist = read("ai/evaluation/v5/closure_checklist.json")
    completion = read("ai/evaluation/v5/completion_state.json")
    if protocol != v5_protocol_audit.build() or completion != v5_completion.build():
        raise ValueError("Tracked protocol or completion checkpoint drift")
    if read("ai/evaluation/v5/experiment_results.json") != v5_evidence.compile_results():
        raise ValueError("Experiment receipt or metric drift")
    result = check_bundle(models, pinned, candidates, protocol, checklist, completion)
    for condition in SERVED:
        row = contract(condition)  # Metadata-only; no artifact deserialization.
        if row["clinical"] is not False or row["accepted"] is not False:
            raise ValueError("Served model governance mismatch")
    return result


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True))
