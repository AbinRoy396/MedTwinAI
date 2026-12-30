"""Bind the seven deliberately served adapters to the historical original inventory."""
import json
import re
from copy import deepcopy
from functools import lru_cache
from pathlib import Path

from ai.model_registry import get_model_metadata
from ai.model_artifacts import MANIFEST
from ai.research_binary_contract import checked_threshold

INVENTORY = Path(__file__).resolve().parent / "evaluation/v5/model_registry.json"
SERVED = {"chronic-kidney-disease": 2, "diabetes": 5, "heart-disease": 8,
          "liver-disease": 11, "pneumonia": 16, "sepsis": 17, "stroke-risk": 18}


class FittedContractError(ValueError):
    """A known incompatibility in the fitted estimator metadata."""


@lru_cache(maxsize=2)
def _validated_inventory(inventory_bytes, manifest_bytes):
    rows = json.loads(inventory_bytes)
    if [row["id"] for row in rows] != list(range(1, 29)):
        raise ValueError("Original inventory identity mismatch.")
    served = set(SERVED.values())
    if {row["id"] for row in rows if row["operational_classification"] == "application-supported"} != served:
        raise ValueError("Runtime availability mismatch.")
    if any(row["clinical"] is not False or row["accepted"] is not False or
           not re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) for row in rows):
        raise ValueError("Invalid original research governance.")
    manifest = json.loads(manifest_bytes)
    expected = {Path(row["artifact"]).name: row["sha256"] for row in rows[:19]}
    if manifest != expected:
        raise ValueError("Release manifest and original inventory disagree.")
    return rows


def inventory():
    # Read both files for every check. Cache only parsing/validation by exact
    # contents, and never expose a mutable reference to cached metadata.
    return deepcopy(_validated_inventory(INVENTORY.read_bytes(), MANIFEST.read_bytes()))


def contract(condition):
    if condition not in SERVED:
        raise ValueError("Unsupported runtime model.")
    row = _validated_inventory(INVENTORY.read_bytes(), MANIFEST.read_bytes())[SERVED[condition] - 1]
    metadata = get_model_metadata(condition)
    expected_status = "synthetic_demo" if condition in {"sepsis", "stroke-risk"} else "candidate_unvalidated"
    if (row["served_endpoint"] != "/predict/" + condition or row["application_explanation"] != "/explain"
            or row["bounded_batch_supported"] is not True or metadata["status"] != expected_status
            or metadata["artifact"] != Path(row["artifact"]).name or row["fitted_labels"] != [0, 1]):
        raise ValueError("Runtime model contract mismatch.")
    return deepcopy(row)


def validate_adapter(condition, adapter, *, row=None):
    row = contract(condition) if row is None else row
    if condition == "pneumonia":
        if adapter.feature_names != ["pixels"] or adapter.model.n_features_in_ != 784:
            raise FittedContractError("artifact_feature_contract_mismatch")
    elif list(adapter.feature_names) != row["features"] or adapter.model.n_features_in_ != len(row["features"]):
        raise FittedContractError("artifact_feature_contract_mismatch")
    threshold = .5 if row["threshold"] is None else row["threshold"]
    try:
        actual = checked_threshold(adapter.model.classes_, getattr(adapter, "threshold", .5))
    except (AttributeError, ValueError, TypeError):
        raise FittedContractError("artifact_feature_contract_mismatch") from None
    if actual != threshold:
        raise FittedContractError("artifact_threshold_mismatch")
    return row
