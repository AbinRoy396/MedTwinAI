"""Score late arrivals without refitting or changing earlier membership locks."""
import json
from pathlib import Path

import joblib
from threadpoolctl import threadpool_limits

from scripts.v166_ecg import ROOT, cohort, evaluate, previous, sha, waves


def run():
    directory = Path("ai/evaluation/v166")
    report = json.loads((directory / "ecg_robustness.json").read_text())
    path = ROOT / "v166_ecg.joblib"
    if sha(path) != report["model"]:
        raise ValueError("Candidate changed")
    model = joblib.load(path)["model"]
    picked, manifest = cohort()
    _, _, digest, people, seen, _ = waves(False)
    if digest != report["training"]:
        raise ValueError("Development changed")
    for fold in ("9", "10"):
        seen.update((ROOT / ("fold" + fold + ".lock")).read_text().splitlines())
    late = [(r, labels) for r, labels in picked if manifest[r["filename_lr"] + ".dat"] not in seen]
    result = evaluate(ROOT, late, people, seen, manifest, model, previous("ecg"), "late")
    (directory / "ecg_late_arrivals.json").write_text(
        json.dumps(result, indent=2, allow_nan=False, default=lambda v: v.tolist()) + "\n"
    )


if __name__ == "__main__":
    with threadpool_limits(1):
        run()
