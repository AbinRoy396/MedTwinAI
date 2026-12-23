"""Local read-only V2 evidence compilation. No weights or individual scores exported."""

from pathlib import Path
import hashlib, json
import numpy as np
from scipy.special import logit, expit
from scipy.optimize import minimize
from sklearn.metrics import f1_score

BASE = Path("ai/evaluation")
CACHE = Path("D:/MedTwinAI-v170")


def read(name):
    return json.loads((BASE / name).read_text(encoding="utf-8-sig"))


def calibration(y, p, t):
    if not np.isfinite(p).all() or not ((p >= 0) & (p <= 1)).all() or set(y) != {0, 1}:
        raise ValueError("invalid scores")
    out = dict(
        weighted_f1=f1_score(y, p >= t, average="weighted"), intercept=None, slope=None
    )
    x = logit(np.clip(p.astype(float), 1e-6, 1 - 1e-6))
    if (
        x.std() < 1e-8
        or x[y == 1].min() >= x[y == 0].max()
        or x[y == 0].min() >= x[y == 1].max()
    ):
        return out
    X = np.column_stack([np.ones_like(x), x])

    def loss(b):
        z = X @ b
        return np.logaddexp(0, z).sum() - y @ z, X.T @ (expit(z) - y)

    fit = minimize(loss, [0.0, 1.0], jac=True, method="BFGS")
    if fit.success:
        out.update(intercept=float(fit.x[0]), slope=float(fit.x[1]))
    return out


def classify(m):
    if not m["panels"]:
        return "BLOCKED"
    if not m["failures"]:
        raise ValueError("absent panel assessment")
    return "FAIL" if any(m["failures"].values()) else "PASS"


def run():
    orig = read("v169/decisions.json")
    replay = read("v170/replay.json")
    stats = read("v170/statistics.json")
    if set(replay) != set(orig) or len(replay) != 28:
        raise ValueError("inventory")
    rows = {}
    lines = [
        "# V2 model status",
        "",
        "Table A supplements [full original metrics](V170_ORIGINALS.md) and [intervals](../ai/evaluation/v170/statistics.json). Technical PASS requires a verified hash and recorded loaded inference with prior decision replay. Six has only a probe. Remaining technical blocks passed load checks only. Performance combines the prior panels under unchanged rules. Independent FAIL indicates a demonstrated disqualifying performance failure, without implying that an independent cohort was available. No new external cohorts.",
        "",
        "ID | Original | Technical | Performance | Independent | Next evidence",
        "---|---|---|---|---|---",
    ]
    for k, m in orig.items():
        r = replay[k]
        with open(r["artifact"], "rb") as stream:
            h = hashlib.file_digest(stream, "sha256").hexdigest()
        if not r["loaded"] or h != r["expected"] or h != m["sha256"]:
            raise ValueError(k)
        inference = "metrics" in r
        if inference:
            a = np.load(CACHE / (k + ".npz"))
            b = np.load(CACHE.parent / "MedTwinAI-v169" / (k + ".npz"))
            for key in ["truth", "decision"]:
                np.testing.assert_array_equal(a[key], b[key])
        tech = "PASS" if inference else "BLOCKED"
        perf = classify(m)
        status = m["status"]
        rows[k] = dict(
            model=m["model"],
            task=m["task"],
            sha256=h,
            technical=tech,
            performance=perf,
            independent=status,
            required=m["next"],
            historical_panels=m["panels"],
            missing=m["missing"],
            failures=m["failures"],
        )
        lines.append(" | ".join([k, m["model"], tech, perf, status, m["next"]]))
    extra = {}
    for k, m in stats.items():
        if "_" in k and not k.startswith("3_"):
            continue
        a = np.load(CACHE / (k.split("_")[0] + ".npz"))
        y, p = a["truth"], a["scores"]
        if k.startswith("3_"):
            j = replay["3"]["labels"].index(k[2:])
            y, p = y[:, j], p[:, j]
        extra[k] = calibration(y, p, m["threshold"])
    for k, m in read("v170/replication_statistics.json").items():
        if k.startswith("survey_"):
            a = np.load(CACHE / ("survey" + k.split("_")[1] + ".npz"))
            y, p = a["truth"], a["scores"]
        else:
            a = np.load(CACHE / "replication.npz")
            y, p = a["truth"], a[k.split("_")[1]]
            if k.startswith("retained"):
                y, p = y[a["keep"]], p[a["keep"]]
        extra[k] = calibration(y, p, m["threshold"])
    lines += [
        "",
        "## Table B",
        "",
        "See [nine operating rules and challengers](V170_CHALLENGERS.md) and [development controls](V2_STUDIES.md). No new acceptance.",
        "",
        "## Table C",
        "",
        "Task | Original IDs | Validated originals | Validated replacements | Missing evidence",
        "---|---|---|---|---",
    ]
    for task in sorted(set(m["task"] for m in orig.values())):
        ids = [k for k, m in orig.items() if m["task"] == task]
        lines.append(
            " | ".join(
                [
                    task,
                    ", ".join(ids),
                    "0",
                    "0",
                    ", ".join(orig[k]["next"] for k in ids),
                ]
            )
        )
    Path("docs/V2_MODEL_STATUS.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    (BASE / "v2/matrix.json").write_text(
        json.dumps(dict(originals=rows, calibration=extra), indent=2, allow_nan=False)
        + "\n"
    )


if __name__ == "__main__":
    run()
