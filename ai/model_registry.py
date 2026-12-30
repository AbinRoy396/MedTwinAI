"""Single source of truth for deployability and governance of AI model artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


REGISTRY_PATH = Path(__file__).resolve().parent / "models" / "registry.json"
VALID_STATUSES = {"candidate_unvalidated", "synthetic_demo", "validated"}
REQUIRED_METADATA_FIELDS = {
    "artifact",
    "version",
    "status",
    "data_source",
    "dataset_card",
    "model_card",
    "metrics_file",
    "warning",
    "provenance",
    "credential_gate_required",
    "data_release_status",
    "review_required",
    "synthetic_fallback_allowed",
}


def _validate_metadata(condition_id: str, metadata: dict[str, Any]) -> None:
    missing = sorted(REQUIRED_METADATA_FIELDS - set(metadata))
    if missing:
        raise ValueError(f"{condition_id}: missing required governance fields: {', '.join(missing)}")
    if metadata.get("status") not in VALID_STATUSES:
        raise ValueError(f"{condition_id}: invalid model status.")
    if not metadata.get("warning"):
        raise ValueError(f"{condition_id}: a governance warning is required.")
    provenance = metadata.get("provenance")
    if not isinstance(provenance, dict):
        raise ValueError(f"{condition_id}: provenance must be an object describing source, license, and collection context.")
    required_provenance = {"source", "collection_context", "license", "review_status"}
    missing_provenance = sorted(required_provenance - set(provenance))
    if missing_provenance:
        raise ValueError(f"{condition_id}: provenance missing required keys: {', '.join(missing_provenance)}")
    if not isinstance(metadata.get("credential_gate_required"), bool):
        raise ValueError(f"{condition_id}: credential_gate_required must be a boolean.")
    if not isinstance(metadata.get("review_required"), bool):
        raise ValueError(f"{condition_id}: review_required must be a boolean.")
    if not isinstance(metadata.get("synthetic_fallback_allowed"), bool):
        raise ValueError(f"{condition_id}: synthetic_fallback_allowed must be a boolean.")


def load_model_registry() -> dict[str, dict[str, Any]]:
    """Load and minimally validate model governance metadata."""
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    models = registry.get("models", {})
    if not isinstance(models, dict):
        raise ValueError("Model registry must contain a 'models' object.")
    for condition_id, metadata in models.items():
        if not isinstance(metadata, dict):
            raise ValueError(f"{condition_id}: registry entries must be objects.")
        _validate_metadata(condition_id, metadata)
    return models


MODEL_REGISTRY = load_model_registry()

# Separate from the historical demo loader. No joblib fallback or downloaded paths.
RESEARCH_STATES = {"synthetic_demo", "candidate_unvalidated", "research_evaluated",
                   "externally_validated_research"}
RESEARCH_BENCHMARKS = json.loads(REGISTRY_PATH.read_text(encoding="utf8")).get("research_v15", {})


def get_model_metadata(condition_id: str) -> dict[str, Any]:
    try:
        return MODEL_REGISTRY[condition_id]
    except KeyError as error:
        raise KeyError(f"Unknown model condition: {condition_id}") from error


def requires_real_data_gate(condition_id: str) -> bool:
    return bool(get_model_metadata(condition_id).get("credential_gate_required", False))
