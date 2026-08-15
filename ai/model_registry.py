"""Single source of truth for deployability and governance of AI model artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


REGISTRY_PATH = Path(__file__).resolve().parent / "models" / "registry.json"
VALID_STATUSES = {"candidate_unvalidated", "synthetic_demo", "validated"}


def load_model_registry() -> dict[str, dict[str, Any]]:
    """Load and minimally validate model governance metadata."""
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    models = registry.get("models", {})
    if not isinstance(models, dict):
        raise ValueError("Model registry must contain a 'models' object.")
    for condition_id, metadata in models.items():
        if metadata.get("status") not in VALID_STATUSES:
            raise ValueError(f"{condition_id}: invalid model status.")
        if not metadata.get("warning"):
            raise ValueError(f"{condition_id}: a governance warning is required.")
    return models


MODEL_REGISTRY = load_model_registry()


def get_model_metadata(condition_id: str) -> dict[str, Any]:
    try:
        return MODEL_REGISTRY[condition_id]
    except KeyError as error:
        raise KeyError(f"Unknown model condition: {condition_id}") from error
