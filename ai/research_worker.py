"""CPU-only single prediction subprocess for known, operator-trusted artifacts."""
from hashlib import sha256
from io import BytesIO
import json
import math
import os
from pathlib import Path
import stat
import sys

from ai.research_binary_contract import checked_threshold
from ai.research_inputs import CONTRACTS, features_for, validate_inputs
from ai.research_registry import load_research_registry

MAX_ARTIFACT = 32 * 1024 * 1024
MAX_BODY = 256 * 1024


def artifact_bytes(root, filename, expected):
    if not root.is_absolute():
        raise ValueError("artifact_root_invalid")
    path = root / filename
    if path.is_symlink() or path.resolve().parent != root.resolve():
        raise ValueError("artifact_path_invalid")
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) |
                 getattr(os, "O_BINARY", 0) | getattr(os, "O_NONBLOCK", 0))
    with os.fdopen(fd, "rb") as source:
        info = os.fstat(source.fileno())
        if not stat.S_ISREG(info.st_mode) or not 0 < info.st_size <= MAX_ARTIFACT:
            raise ValueError("artifact_type_invalid")
        data = source.read(MAX_ARTIFACT + 1)
    if len(data) > MAX_ARTIFACT or sha256(data).hexdigest() != expected:
        raise ValueError("artifact_integrity_failed")
    return BytesIO(data)


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("ambiguous_input")
        result[key] = value
    return result


def binary_score(scores):
    import numpy as np

    values = np.asarray(scores)
    if (values.shape != (1, 2) or values.dtype.kind not in "fiu"
            or not np.all((values >= 0) & (values <= 1))
            or not math.isclose(float(values.sum()), 1., abs_tol=1e-6)):
        raise ValueError("invalid_model_output")
    return float(values[0, 1])


def single_logit_score(output):
    """Reject invalid logits before sigmoid can turn infinity into certainty."""
    import torch
    if (not isinstance(output, torch.Tensor) or not output.is_floating_point()
            or tuple(output.shape) not in ((1,), (1, 1)) or not torch.isfinite(output).all()):
        raise ValueError("invalid_neural_output")
    return output.sigmoid().item()


def predict(model_id, root, body):
    task, _, _, columns = CONTRACTS[model_id]
    values = validate_inputs(model_id, body)
    if task == "ecg":
        from ai.ecg_quality import quality_issue

        if quality_issue(values.leads, 100, 12):
            raise ValueError("insufficient_ecg_quality")
    artifact = load_research_registry()["models"][model_id]["artifact"]
    raw = artifact_bytes(root, artifact["filename"], artifact["sha256"])
    if task in {"ecg", "cxr"}:
        import torch
        from scripts.phase19_imaging import network

        if artifact["format"] != "pytorch_state_dict":
            raise ValueError("artifact_type_invalid")
        torch.set_num_threads(1)
        model = network(task)
        model.load_state_dict(torch.load(raw, map_location="cpu", weights_only=True), strict=True)
        model.eval()
        if task == "ecg":
            inputs = torch.tensor(values.leads, dtype=torch.float32).reshape(1, 12, 1000)
        else:
            inputs = torch.tensor(values.pixels, dtype=torch.float32).reshape(1, 1, 28, 28) / 255
        with torch.inference_mode():
            score = single_logit_score(model(inputs))
        threshold = .5
    else:
        import joblib
        from threadpoolctl import threadpool_limits

        if artifact["format"] != "joblib":
            raise ValueError("artifact_type_invalid")
        payload = joblib.load(raw)
        if payload.get("task", payload.get("version")) != task or tuple(payload["feature_order"]) != columns:
            raise ValueError("checkpoint_contract_mismatch")
        if payload.get("missingness_only", False):
            raise ValueError("checkpoint_contract_mismatch")
        model = payload.get("estimator", payload.get("model"))
        if hasattr(model, "steps") and hasattr(model[-1], "n_jobs"):
            model[-1].n_jobs = 1
        threshold = checked_threshold(model.classes_, payload["threshold"])
        if model.n_features_in_ != len(columns):
            raise ValueError("checkpoint_contract_mismatch")
        if task != "sepsis_research_v1" and tuple(model.feature_names_in_) != columns:
            raise ValueError("checkpoint_contract_mismatch")
        with threadpool_limits(limits=1):
            scores = model.predict_proba(features_for(task, values, columns))
        score = binary_score(scores)
    if not (math.isfinite(score) and 0 <= score <= 1 and math.isfinite(threshold) and 0 <= threshold <= 1):
        raise ValueError("invalid_model_output")
    return {"score": score, "positive_class": bool(score >= threshold), "threshold": threshold}


if __name__ == "__main__":
    try:
        content = sys.stdin.buffer.read(MAX_BODY + 1)
        if len(content) > MAX_BODY:
            raise ValueError("bounded_input_exceeded")
        # Validate before reading checkpoint bytes.
        try:
            body = json.loads(content, object_pairs_hook=unique_fields)
            validate_inputs(sys.argv[1], body)
        except (ValueError, TypeError, KeyError):
            print('{"error":"invalid_input"}')
        else:
            print(json.dumps(predict(sys.argv[1], Path(sys.argv[2]), body), allow_nan=False))
    except FileNotFoundError:
        print('{"error":"artifact_missing"}')
    except Exception:
        print('{"error":"research_unavailable"}')
