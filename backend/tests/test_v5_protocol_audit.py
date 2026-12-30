"""Historical protocol claims are derived from public aggregate receipts only."""
import json

import pytest

from scripts import v5_protocol_audit


def test_historical_comparability_is_limited_to_paired_development_receipts():
    matrix = v5_protocol_audit.build()
    assert matrix["originals_verified"] == 28
    assert matrix["candidate_entries"] == 28
    assert matrix["candidate_binaries_verified"] == 13
    assert matrix["synthetic_contracts_replayed"] == 11
    assert len(matrix["later_research_receipts"]) == 16
    for task in ("diabetes", "liver"):
        pair = matrix["paired_development"][task]
        assert len(pair["frontier"]) == 2
        assert all(name.startswith("v164_") for name in pair["frontier"])
    assert all(row["clinical"] is False and row["independent_validation"] is False
               for row in matrix["candidates"])
    assert all(row["comparable_group"] != "v164:ckd" for row in matrix["candidates"]
               if row["name"].startswith("v17_"))
    assert all(row["artifact_status"] == "no binary locator recorded"
               for row in matrix["candidates"] if row["name"].startswith("v31:"))
    assert "v164:diabetes" in json.dumps(matrix)


def test_protocol_audit_rejects_changed_training_source(monkeypatch):
    original = v5_protocol_audit.read
    def changed(path):
        value = original(path)
        if path == "ai/evaluation/v5/candidate_registry.json":
            value[0]["source_sha256"] = "0" * 64
        return value
    monkeypatch.setattr(v5_protocol_audit, "read", changed)
    with pytest.raises(ValueError, match="v164 protocol mismatch"):
        v5_protocol_audit.build()
