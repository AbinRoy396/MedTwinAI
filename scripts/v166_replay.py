"""Run the pinned baseline into a new directory only."""

from pathlib import Path

from scripts import v163 as base
from scripts import v163_run as runner

if __name__ == "__main__":
    base.OUT = runner.OUT = Path("ai/evaluation/v166")
    base.PRIVATE = runner.PRIVATE = (base.BASE / "MedTwinAI-v166").resolve()
    runner.run()
    for name, new in [
        ("fresh_evaluation_results", "fresh_model_results"),
        ("artifact_checksums", "baseline_checksums"),
    ]:
        (base.OUT / (name + ".json")).replace(base.OUT / (new + ".json"))
