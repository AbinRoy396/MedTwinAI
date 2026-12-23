"""Test serial tree reduction without touching the serialized estimators."""

import hashlib, json
from pathlib import Path
import numpy as np
from scripts import v164 as v, v163 as b


def run():
    report = {}
    for i in (22, 23, 24):
        o = v.original(i)
        f, c, s, g = b.load_task(
            o["task"], b.BASE / "MedTwinAI-phase21/data" if i == 23 else b.D
        )
        _, _, idx = b.split_task(o["task"], f, c, g)
        b.require(
            c == o["feature_order"] and s["sha256"] == o["dataset"]["sha256"],
            "contract",
        )
        x = f.iloc[idx][c]
        if o["missingness_only"]:
            x = x.isna().astype(float)
        ref = np.load(b.BASE / "MedTwinAI-v170" / (str(i) + ".npz"))
        np.testing.assert_array_equal(ref["truth"], f.target.iloc[idx])
        model = o.get("model", o.get("estimator"))
        result = report[i] = {}
        for jobs in (2, 1):
            model.set_params(extratreesclassifier__n_jobs=jobs)
            scores = np.array([b.positive(o, x) for _ in range(5)])
            calls = scores >= o["threshold"]
            result[jobs] = dict(
                unique_scores_sha256=sorted(
                    {hashlib.sha256(p.tobytes()).hexdigest() for p in scores}
                ),
                changed_calls=int((calls != ref["decision"]).sum()),
                max_difference=float(abs(scores - ref["scores"]).max()),
            )
    Path("ai/evaluation/v2/reduction.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )


if __name__ == "__main__":
    run()
