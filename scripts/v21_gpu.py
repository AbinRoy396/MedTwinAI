"""Verify installed CUDA payloads against wheel RECORD and record publisher pins."""

from importlib.metadata import distribution
from pathlib import Path
import json, base64, hashlib, re

ROOT = Path("D:/MedTwinAI-v21")
OUT = Path("ai/evaluation/v21")


def run():
    data = {}
    for name, version in [("torch", "2.14.1+cu130"), ("torchvision", "0.29.1+cu130")]:
        dist = distribution(name)
        if dist.version != version:
            raise ValueError(name)
        wheel = f"{name}-{version}-cp312-cp312-win_amd64.whl"
        index = (ROOT / (name + ".html")).read_text(encoding="utf8").replace("%2B", "+")
        hashes = set(re.findall(re.escape(wheel) + r"#sha256=([a-f0-9]{64})", index))
        if len(hashes) != 1:
            raise ValueError("publisher pin")
        checked = 0
        for f in dist.files:
            if not f.hash or f.hash.mode != "sha256":
                continue
            with f.locate().open("rb") as stream:
                h = hashlib.file_digest(stream, "sha256")
            if (
                base64.urlsafe_b64encode(h.digest()).decode().rstrip("=")
                != f.hash.value
            ):
                raise ValueError(str(f))
            checked += 1
        if not checked:
            raise ValueError("missing RECORD")
        data[name] = dict(
            wheel=wheel, index_sha256=hashes.pop(), verified_record_files=checked
        )
    import torch, torchvision

    if not torch.cuda.is_available():
        raise ValueError("GPU missing")
    boxes = torch.tensor([[0.0, 0.0, 1.0, 1.0], [0.0, 0.0, 1.0, 1.0]], device="cuda")
    if torchvision.ops.nms(
        boxes, torch.tensor([0.8, 0.2], device="cuda"), 0.5
    ).tolist() != [0]:
        raise ValueError("NMS")
    (OUT / "cuda.json").write_text(json.dumps(data, indent=2) + "\n")
    from scripts.v2_precision import run as precision

    precision("v21/precision.json")


if __name__ == "__main__":
    run()
