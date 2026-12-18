"""Paired offline audit of original 23 and its frozen v168 development cutoff."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.v167_policy import assess
from scripts.v169_report import load
from scripts.v170_external_binary import metrics, preflight, require, review

CANDIDATE = "v168-23-cutoff-0216"
WEIGHTS = "53cf4f1582f9e21161267f0aa0d661d51bd324497af04135427f10939c26d87b"
CUTOFF = 0.216


def compare(plan, prior, rows, *, draws=1000):
    require(plan["original"] == 23 and plan["sha256"] == WEIGHTS, "wrong parent")
    require(plan.get("candidate") == CANDIDATE and plan.get("candidate_threshold") == CUTOFF,
            "comparison must be prespecified")
    record = load("../v168/development_thresholds")["23"]
    require(record["independent"] is False and record["sha256"] == WEIGHTS
            and record["development"]["threshold"] == CUTOFF
            and not assess(23, record["development"]), "development evidence drift")
    groups = preflight(plan, prior, rows)
    original = review(plan, prior, rows, draws=draws)
    sites = {}
    for site, panel in groups.items():
        y = np.array([r["label"] for r in panel])
        scores = np.array([r["score"] for r in panel])
        m = metrics(y, scores, CUTOFF)
        m["failures"] = assess(23, m)
        # On identical probabilities only this half-open interval changes calls.
        changed = (scores >= plan["threshold"]) & (scores < CUTOFF)
        m["additional_misses"] = int(changed[y == 1].sum())
        m["false_alarms_avoided"] = int(changed[y == 0].sum())
        # Conditional on class counts, resampling changed flags is binomial.
        rng = np.random.default_rng(170)
        for label, metric, sign in ((1, "sensitivity", -1), (0, "specificity", 1)):
            flags = changed[y == label]
            delta = sign * rng.binomial(len(flags), flags.mean(), draws) / len(flags)
            m[metric + "_delta_ci95"] = np.quantile(delta, [.025, .975]).tolist()
        sites[site] = m
    return dict(original_review=original, candidate_review=dict(
        candidate=CANDIDATE, parent=23, sha256=WEIGHTS, threshold=CUTOFF,
        protocol_sha256=plan["protocol_sha256"], sites=sites,
        status="NUMERICAL_FAILURE" if any(m["failures"] for m in sites.values())
        else "REVIEW_REQUIRED"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("plan", "prior", "rows"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    inputs = [json.loads(p.read_text(encoding="utf8")) for p in (args.plan, args.prior, args.rows)]
    print(json.dumps(compare(*inputs), indent=2, allow_nan=False))
