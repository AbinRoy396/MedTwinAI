"""Compare clean CPU replay to v170 without retaining patient-level output."""

import json
from pathlib import Path
import numpy as np

root = Path("D:/MedTwinAI-v2/replay")
public = Path("ai/evaluation")


def verify():
    original = json.loads((public / "v170/replay.json").read_text())
    fresh = json.loads((root / "baseline/fresh_evaluation_results.json").read_text())
    env = json.loads((root / "baseline/reproducibility_manifest.json").read_text())
    results = {}
    if len(fresh) != 28 or set(fresh) != set(original):
        raise ValueError("partial replay")
    for k, r in fresh.items():
        prior = original[k]
        if (
            not r["loaded"]
            or r["sha256"] != prior["sha256"]
            or r.get("dataset_sha256") != prior.get("dataset_sha256")
            or ("metrics" in r) != ("metrics" in prior)
        ):
            raise ValueError("evidence drift " + k)
        row = results[k] = dict(
            loaded=True,
            weights=r["sha256"],
            dataset=r.get("dataset_sha256"),
            scored="metrics" in r,
        )
        if row["scored"]:
            with (
                np.load(root / (k + ".npz")) as a,
                np.load(root.parent.parent / "MedTwinAI-v170" / (k + ".npz")) as b,
            ):
                for key in ("truth", "decision"):
                    np.testing.assert_array_equal(a[key], b[key])
                delta = np.abs(a["scores"].astype(float) - b["scores"])
                row.update(
                    decision_changes=0,
                    changed_scores=int(np.count_nonzero(delta)),
                    max_delta=float(delta.max()),
                )
    (public / "v2/replay.json").write_text(
        json.dumps(dict(environment=env, results=results), indent=2, allow_nan=False)
        + "\n"
    )
    print(
        "changed scores",
        [
            (k, r["changed_scores"], r["max_delta"])
            for k, r in results.items()
            if r.get("changed_scores")
        ],
    )


if __name__ == "__main__":
    verify()
