import json
from pathlib import Path

import torch

from scripts.v2_precision import run

root = Path("ai/evaluation/v25")
for label, tf32, cudnn in [
    ("strict", False, True),
    ("native", False, False),
    ("fast", True, True),
]:
    torch.backends.cudnn.enabled = cudnn
    torch.backends.cuda.matmul.allow_tf32 = tf32
    torch.backends.cudnn.allow_tf32 = tf32
    run("v25/" + label + ".json")
    d = json.loads((root / (label + ".json")).read_text())
    print(label, d["changes"], d["runs"]["cudafloat32"]["max_abs_delta"], flush=True)
