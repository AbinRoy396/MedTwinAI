"""Audit historical candidate comparability without opening model binaries or patient data."""

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EVAL = ROOT / "ai/evaluation"
OUTPUT = EVAL / "v5/protocol_matrix.json"


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf8"))


def build():
    originals = read("ai/evaluation/v5/model_registry.json")
    pinned = read("ai/evaluation/v5/original_artifact_recheck.json")
    candidates = read("ai/evaluation/v5/candidate_registry.json")
    digest_audit = read("ai/evaluation/v5/strict_candidate_digest_audit.json")
    replay = read("ai/evaluation/v5/strict_candidate_replay.json")
    recovery = read("ai/evaluation/v164/recovery.json")
    nested = read("ai/evaluation/v17/experiments.json")["development"]
    indexed = read("ai/evaluation/v21/candidates.json")
    if (len(originals) != 28 or len(pinned) != 28 or len(candidates) != 28 or
            {row["id"] for row in originals} != set(range(1, 29))):
        raise ValueError("historical inventory incomplete")
    original_by_id = {row["id"]: row for row in originals}
    if any(row["status"] != "verified" or row["sha256"] != original_by_id[row["id"]]["sha256"]
           for row in pinned):
        raise ValueError("original digest evidence inconsistent")
    status = {row["name"]: row["status"] for row in digest_audit}
    replayed = {row["name"]: row for row in replay["results"]}
    if len(status) != len(candidates) or set(status) != {row["name"] for row in candidates}:
        raise ValueError("candidate digest inventory inconsistent")
    variants = {}
    for task, parent in recovery.items():
        variants[parent["artifact"]] = (task, parent, parent)
        if "balanced_experiment" in parent:
            variant = parent["balanced_experiment"]
            variants[variant["artifact"]] = (task, parent, variant)
    rows = []
    for candidate in candidates:
        name = candidate["name"]
        state = status[name]
        if state not in {"verified", "no binary locator recorded", "not present in supplied roots"}:
            raise ValueError("candidate artifact mismatch or invalid status")
        if not candidate["parents"] or any(parent not in original_by_id for parent in candidate["parents"]):
            raise ValueError("candidate parent missing")
        row = dict(name=name, parents=candidate["parents"], receipt=candidate["receipt"],
                   artifact_sha256=candidate["artifact_sha256"], artifact_status=state,
                   training_script=candidate["training"], algorithm=candidate["algorithm"],
                   dataset_sha256=candidate["source_sha256"], threshold=candidate["threshold"],
                   decision=candidate["decision"], clinical=False,
                   independent_validation=False, comparable_group=None,
                   metric_basis=None, development=None, replay_verified=False)
        if name in variants:
            task, parent, item = variants[name]
            metrics = item["development"]
            if (item["sha256"] != candidate["artifact_sha256"] or
                    candidate["source_sha256"] != parent["source_sha256"] or
                    item["features"] != parent["features"] or
                    item["folds"] != parent["folds"] or
                    metrics["threshold"] != candidate["threshold"] or
                    metrics["sample_count"] != parent["development"]["sample_count"] or
                    metrics["positive_count"] != parent["development"]["positive_count"] or
                    metrics["negative_count"] != parent["development"]["negative_count"]):
                raise ValueError("v164 protocol mismatch")
            row.update(comparable_group=f"v164:{task}",
                       metric_basis="same development cohort, stratified grouped five-fold seed 164",
                       development={key: metrics[key] for key in
                                    ("sample_count", "positive_count", "sensitivity", "specificity",
                                     "auroc", "brier", "threshold")})
        elif name.startswith("v17_"):
            item = next((value for value in nested.values() if value["artifact"] == name), None)
            if (item is None or item["sha256"] != candidate["artifact_sha256"] or
                    item["dataset"] != candidate["source_sha256"] or
                    item["metrics"]["threshold"] != candidate["threshold"]):
                raise ValueError("v17 protocol mismatch")
            metrics = item["metrics"]
            row.update(comparable_group="v17:" + name,
                       metric_basis="nested stratified grouped four-fold seed 170; not paired with v164",
                       development={key: metrics[key] for key in
                                    ("sample_count", "positive_count", "sensitivity", "specificity",
                                     "auroc", "brier", "threshold")})
        elif name.startswith("v21:"):
            item = indexed[name.split(":", 1)[1]]
            if (item["weights"] != candidate["artifact_sha256"] or
                    item["source"] != candidate["source_sha256"] or
                    item["threshold"] != candidate["threshold"]):
                raise ValueError("v21 compatibility index mismatch")
            row["metric_basis"] = "compatibility index only; no binary locator or paired protocol"
        else:
            row["metric_basis"] = "study or separate development procedure; no paired candidate comparison"
        if name in replayed:
            r = replayed[name]
            if (state != "verified" or r["sha256"] != candidate["artifact_sha256"] or
                    r["threshold"] != candidate["threshold"]):
                raise ValueError("candidate replay conflict")
            row["replay_verified"] = True
        rows.append(row)

    paired = {}
    for task in ("diabetes", "liver"):
        group = [row for row in rows if row["comparable_group"] == f"v164:{task}"]
        if len(group) != 2 or any(row["artifact_status"] != "verified" for row in group):
            raise ValueError("paired development comparison unavailable")
        # Sensitivity and specificity are both retained; neither candidate dominates.
        frontier = [row["name"] for row in group if not any(
            other is not row and other["development"]["sensitivity"] >= row["development"]["sensitivity"]
            and other["development"]["specificity"] >= row["development"]["specificity"]
            and (other["development"]["sensitivity"] > row["development"]["sensitivity"]
                 or other["development"]["specificity"] > row["development"]["specificity"])
            for other in group)]
        paired[task] = dict(protocol=f"v164:{task}", frontier=frontier,
                            decision="no unique development winner; sensitivity and specificity trade off")
    later_receipts = []
    for version in ("v32", "v33"):
        for task in ("ckd", "diabetes", "heart", "liver", "ecg", "image", "sepsis", "stroke"):
            path = f"ai/evaluation/{version}/{task}.json"
            receipt = read(path)
            if not isinstance(receipt, dict):
                raise ValueError("later research receipt invalid")
            later_receipts.append(dict(path=path, indexed_replacement_artifact=False,
                                       scope="research study; not a new candidate registry entry"))
    return dict(originals_verified=28, candidate_entries=len(rows),
                candidate_binaries_verified=sum(row["artifact_status"] == "verified" for row in rows),
                synthetic_contracts_replayed=sum(row["replay_verified"] for row in rows),
                paired_development=paired, later_research_receipts=later_receipts,
                candidates=rows,
                scope="historical development protocol audit, not new independent evaluation",
                clinical_approval=False)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    report = build()
    encoded = json.dumps(report, indent=2, allow_nan=False) + "\n"
    if args.write:
        OUTPUT.write_text(encoded, encoding="utf8")
    elif OUTPUT.read_text(encoding="utf8") != encoded:
        raise ValueError("protocol matrix drift")
    print(report["originals_verified"], report["candidate_entries"],
          report["candidate_binaries_verified"], report["synthetic_contracts_replayed"])
