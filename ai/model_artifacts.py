"""Verify the bytes passed to runtime model deserializers."""

import json
from os import fstat
import re
from hashlib import sha256
from hmac import compare_digest
from io import BytesIO
from pathlib import Path

MODEL_ROOT = Path(__file__).resolve().parent / "models"
MANIFEST = MODEL_ROOT / "release_manifest.json"
MAX_ARTIFACT_BYTES = 128 * 1024 * 1024


class ArtifactVerificationError(ValueError):
    pass


def verified_artifact(path, *, deployment_digest=None):
    path = Path(path).resolve()
    if deployment_digest is None:
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        digest = manifest.get(path.name) if path.parent == MODEL_ROOT else None
    else:
        digest = deployment_digest
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
        raise ArtifactVerificationError("Model artifact is not approved.")
    with path.open("rb") as artifact:
        size = fstat(artifact.fileno()).st_size
        if size > MAX_ARTIFACT_BYTES:
            raise ArtifactVerificationError("Configured model artifact failed integrity verification.")
        content = artifact.read(size + 1)
    if len(content) != size or not compare_digest(sha256(content).hexdigest(), digest.lower()):
        raise ArtifactVerificationError("Configured model artifact failed integrity verification.")
    return BytesIO(content)


def load_verified_joblib(path, *, deployment_digest=None):
    import joblib

    return joblib.load(verified_artifact(path, deployment_digest=deployment_digest))


def load_verified_weights(path, *, map_location):
    import torch

    return torch.load(verified_artifact(path), map_location=map_location, weights_only=True)
