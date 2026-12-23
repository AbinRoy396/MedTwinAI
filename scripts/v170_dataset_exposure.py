"""Generate a conservative dataset-exposure inventory through v1.7.0.

Usage: python -m scripts.v170_dataset_exposure
This tool never claims patient independence from dataset names or row hashes.
"""
import json
from pathlib import Path

from scripts.v170_evidence_gate import ROOT, audit


def build_registry(decisions, provenance):
    records = {}
    for model_id, item in sorted(decisions.items(), key=lambda pair: int(pair[0])):
        manifest = provenance.get(model_id) or {}
        for panel in item.get("panels") or []:
            source = panel["dataset"]
            record = records.setdefault(source, {
                "dataset": source,
                "model_ids": [],
                "previously_scored": True,
                "untouched_confirmation_eligible": False,
                "patient_identity_verified_for_all": True,
                "identity_limitations": [],
                "observed_panel_sizes": [],
            })
            record["model_ids"].append(int(model_id))
            record["observed_panel_sizes"].append(panel.get("sample_count"))
            # Panel-level subject separation is not the same as cross-source
            # patient linkage. Both are required before external acceptance.
            patient_verified = panel.get("verified") is True and manifest.get("patient_ids") is True
            if not patient_verified:
                record["patient_identity_verified_for_all"] = False
                record["identity_limitations"].append(int(model_id))
    # Treat these panels as exposed even if the private working files are absent.
    for source, ids, size in [
        ("PTB-XL 1.0.3 fold 10", [26], 400),
        ("NHANES 2003-04", [21, 28], 4353),
    ]:
        records[source] = dict(
            dataset=source, model_ids=ids, previously_scored=True,
            untouched_confirmation_eligible=False,
            patient_identity_verified_for_all=False,
            identity_limitations=ids.copy(), observed_panel_sizes=[size] * len(ids),
        )
    return {
        "basis": "Previously scored v1.6.9 panels and v1.7.0 replications",
        "warning": "Not an exhaustive training-data exposure inventory. All listed sources are previously examined and cannot be untouched confirmation cohorts.",
        "datasets": sorted(records.values(), key=lambda r: r["dataset"]),
    }


def main():
    folder = ROOT / "ai" / "evaluation" / "v169"
    decisions = json.loads((folder / "decisions.json").read_text(encoding="utf-8-sig"))
    provenance = json.loads((folder / "dataset_provenance.json").read_text(encoding="utf-8-sig"))
    audit(decisions, provenance)
    print(json.dumps(build_registry(decisions, provenance), indent=2))


if __name__ == "__main__":
    main()
