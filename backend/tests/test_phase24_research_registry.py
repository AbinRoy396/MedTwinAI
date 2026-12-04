import json

import pytest

from ai import research_registry
from ai.model_registry import MODEL_REGISTRY
from ai.research_registry import load_research_registry


def test_phase22_research_registry_is_metadata_only_and_separate_from_release_registry():
    registry = load_research_registry()
    models = registry["models"]

    assert registry["artifact_root_env"] == "MEDTWIN_RESEARCH_ARTIFACT_ROOT"
    assert registry["clinical_activation_enabled"] is False
    assert len([key for key in models if key.startswith("phase22-")]) == 5
    assert set(models).isdisjoint(MODEL_REGISTRY)
    for metadata in models.values():
        assert metadata["inference_enabled"] is False
        assert metadata["clinical_ready"] is False
        assert metadata["held_out_test"]["n"] > 0
        assert len(metadata["artifact"]["sha256"]) == 64


def test_phase22_research_registry_rejects_activation_and_path_traversal(tmp_path, monkeypatch):
    registry = json.loads(research_registry.REGISTRY_PATH.read_text(encoding="utf-8"))
    model = registry["models"]["phase22-ckd-extratrees"]
    model["artifact"]["filename"] = "..\\outside.joblib"
    invalid_path = tmp_path / "research_registry.json"
    invalid_path.write_text(json.dumps(registry), encoding="utf-8")
    monkeypatch.setattr(research_registry, "REGISTRY_PATH", invalid_path)
    with pytest.raises(ValueError, match="filename or digest"):
        research_registry.load_research_registry()

    model["artifact"]["filename"] = "phase22_ckd_extra_trees_leaf3.joblib"
    model["inference_enabled"] = True
    invalid_path.write_text(json.dumps(registry), encoding="utf-8")
    with pytest.raises(ValueError, match="cannot be activated"):
        research_registry.load_research_registry()
