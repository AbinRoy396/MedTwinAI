from pathlib import Path
from scripts import v163 as base, v163_run as runner

OUT = Path("ai/evaluation/v167")
PRIVATE = base.BASE / "MedTwinAI-v167"

if __name__ == "__main__":
    base.OUT = runner.OUT = OUT
    base.PRIVATE = runner.PRIVATE = PRIVATE
    runner.run()
    # Legacy decision flags are diagnostics only.
    rows = base.read(OUT / "fresh_evaluation_results.json")
    for r in rows.values():
        r["legacy_screen"] = r.pop("status")
    base.save("fresh_evaluation_results.json", rows)
