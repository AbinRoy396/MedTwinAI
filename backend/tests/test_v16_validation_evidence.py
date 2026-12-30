"""Sanity checks for the generated v1.6 evidence registry."""
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def load_json(relative):
    return json.loads((ROOT / relative).read_text(encoding="utf-8"))


def test_v16_inventory_covers_all_release_and_research_artifacts():
    results = load_json("ai/evaluation/v16_all_model_results.json")
    ids = {row["model_id"] for row in results["models"]}
    manifest = load_json("ai/models/release_manifest.json")
    research = load_json("ai/models/research_registry.json")["models"]
    assert {"release:" + name for name in manifest} <= ids
    assert {"research:" + name for name in research} <= ids
    assert {"research-v15:stroke", "research-v15:sepsis"} <= ids
    assert len(ids) == len(results["models"]) == results["denominator"]


def test_v16_pass_rows_have_held_out_metrics_and_blocked_are_not_fabricated():
    results = load_json("ai/evaluation/v16_all_model_results.json")
    for row in results["models"]:
        if row["validation"] == "PASS":
            assert row["test_samples"] and row["accuracy"] is not None
            assert row["replay_status"] in {"REPRODUCED", "REPRODUCED_MULTI_SITE"}
        elif row["validation"] == "BLOCKED":
            assert row["reason"]
            assert row["accuracy"] is None
    counts = {status: sum(row["validation"] == status for row in results["models"])
              for status in ("PASS", "FAIL", "BLOCKED", "NOT APPLICABLE")}
    assert counts == results["validation_counts"]
    assert results["coverage_percent"] == round(100 * counts["PASS"] / results["denominator"], 2)


def test_release_probe_checks_each_manifested_artifact_hash():
    manifest = load_json("ai/models/release_manifest.json")
    probe = load_json("ai/evaluation/v16_artifact_probe.json")
    rows = {row["artifact"]: row for row in probe["models"]}
    assert set(rows) == set(manifest)
    for name, expected in manifest.items():
        assert rows[name]["sha256"] == expected
        assert rows[name]["expected_sha256"] == expected
