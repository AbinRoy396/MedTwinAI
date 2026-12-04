"""Metadata-only registry for offline research artifacts."""

import json
import math
import re
from pathlib import Path
from typing import Any


REGISTRY_PATH = Path(__file__).resolve().parent / "models" / "research_registry.json"
REQUIRED_ARTIFACT_FIELDS = {"filename", "format", "sha256"}
REQUIRED_TEST_METRICS = {"n", "accuracy", "auroc", "auprc"}
SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")


def load_research_registry() -> dict[str, Any]:
    """Load metadata without resolving, deserializing, or enabling any artifact."""
    registry = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    if not isinstance(registry, dict):
        raise ValueError("Research registry must be a JSON object.")
    if registry.get("schema_version") != 1 or registry.get("clinical_activation_enabled") is not False:
        raise ValueError("Research registry schema or activation policy is invalid.")
    if registry.get("artifact_root_env") != "MEDTWIN_RESEARCH_ARTIFACT_ROOT":
        raise ValueError("Research artifact root must use the configured environment variable.")
    models = registry.get("models")
    if not isinstance(models, dict) or not models:
        raise ValueError("Research registry must contain model metadata.")
    unavailable = registry.get("unavailable_tasks", {})
    if (not isinstance(unavailable, dict) or set(unavailable).intersection(models)
            or any(not isinstance(reason, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{1,100}", reason)
                   for reason in unavailable.values())):
        raise ValueError("Unavailable research tasks must have distinct names and reason codes.")
    for model_id, metadata in models.items():
        if not isinstance(model_id, str) or not isinstance(metadata, dict):
            raise ValueError("Research registry model entries must be named objects.")
        artifact = metadata.get("artifact")
        if not isinstance(artifact, dict) or set(artifact) != REQUIRED_ARTIFACT_FIELDS:
            raise ValueError(f"{model_id}: artifact metadata is invalid.")
        filename = artifact.get("filename")
        digest = artifact.get("sha256")
        if (not isinstance(filename, str) or not filename or "/" in filename or "\\" in filename
                or Path(filename).name != filename
                or not isinstance(digest, str) or SHA256_PATTERN.fullmatch(digest) is None):
            raise ValueError(f"{model_id}: artifact filename or digest is invalid.")
        metrics = metadata.get("held_out_test")
        if not isinstance(metrics, dict) or set(metrics) != REQUIRED_TEST_METRICS:
            raise ValueError(f"{model_id}: held-out test metadata is invalid.")
        if (type(metrics["n"]) is not int or metrics["n"] <= 0
                or any(type(metrics[key]) not in (int, float)
                       or not math.isfinite(float(metrics[key])) or not 0 <= metrics[key] <= 1
                       for key in ("accuracy", "auroc", "auprc"))):
            raise ValueError(f"{model_id}: held-out test metrics are invalid.")
        if metadata.get("inference_enabled") is not False or metadata.get("clinical_ready") is not False:
            raise ValueError(f"{model_id}: offline research artifacts cannot be activated by this registry.")
    return registry
