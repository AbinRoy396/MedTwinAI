"""Read-only artifact SHA-256 and deserialization probe for the release registry."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import joblib
import sklearn
import torch


def main(root: Path, output: Path) -> None:
    expected = json.loads((root / "release_manifest.json").read_text(encoding="utf-8"))
    rows = []
    for name, manifest_hash in sorted(expected.items()):
        path = root / name
        row = {"artifact": name, "expected_sha256": manifest_hash}
        if not path.is_file():
            row.update(status="BLOCKED", reason="Artifact missing")
        else:
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            row["sha256"] = digest
            if digest != manifest_hash:
                row.update(status="FAIL", reason="SHA-256 differs from release manifest")
            elif path.suffix == ".joblib":
                try:
                    model = joblib.load(path)
                    row.update(status="LOAD_OK", python_type=type(model).__name__)
                except Exception as exc:  # record the full error text for investigation
                    row.update(status="LOAD_FAIL", error_type=type(exc).__name__, error=str(exc))
            elif path.suffix == ".pt":
                try:
                    state = torch.load(path, map_location="cpu", weights_only=True)
                    if name == "ecg_model_ptbxl.pt":
                        from ai.imaging.ecg.ecg_model import ECGClassifier
                        model = ECGClassifier()
                    elif name == "cxr_model_chexpert.pt":
                        from torch import nn
                        from torchvision.models import densenet121
                        model = densenet121(weights=None)
                        model.classifier = nn.Sequential(nn.Dropout(0.3), nn.Linear(1024, 512), nn.ReLU(),
                                                         nn.Dropout(0.2), nn.Linear(512, 7))
                    else:
                        raise ValueError("No architecture mapping for checkpoint")
                    model.load_state_dict(state.get("model_state_dict", state), strict=True)
                    row.update(status="STRICT_STATE_LOAD_OK", state_keys=len(state))
                except Exception as exc:
                    row.update(status="LOAD_FAIL", error_type=type(exc).__name__, error=str(exc))
            else:
                row.update(status="NOT_PROBED", reason="Unsupported checkpoint format")
        rows.append(row)
    result = {"python_sklearn": sklearn.__version__, "joblib": joblib.__version__,
              "torch": torch.__version__, "models": rows}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--model-dir", type=Path, default=Path("ai/models"))
    parser.add_argument("--output", type=Path, default=Path("ai/evaluation/v16_artifact_probe.json"))
    args = parser.parse_args()
    main(args.model_dir, args.output)
