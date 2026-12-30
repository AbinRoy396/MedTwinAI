"""Offline review of frozen single-record binary predictions. No acceptance authority."""
import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

from scripts.v167_policy import assess
from scripts.v169_report import load
from scripts.v170_dataset_exposure import build_registry
from scripts.v170_evidence_gate import audit

SUPPORTED = {1, 2, 4, 5, 8, 9, 10, 11, 16, 19, 22, 23, 24, 25, 26}
REQUIRED = ("authorized", "unexposed", "linkage_complete", "labels_adjudicated",
            "inputs_verified", "protocol_frozen", "duplicates_checked")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def token(value):
    return isinstance(value, str) and re.fullmatch("[a-f0-9]{64}", value) is not None


def membership(rows):
    pairs = sorted((r["site"], r["key"]) for r in rows)
    return hashlib.sha256(json.dumps(pairs, separators=(",", ":")).encode()).hexdigest()


def preflight(plan, prior, rows):
    decisions, provenance = load("decisions"), load("dataset_provenance")
    audit(decisions, provenance)
    i = plan["original"]
    require(type(i) is int and i in SUPPORTED, "unsupported endpoint")
    original = decisions[str(i)]
    require(plan["sha256"] == original["sha256"], "original mismatch")
    require(plan["threshold"] == original["threshold"], "threshold drift")
    require(all(plan.get(k) is True for k in REQUIRED), "missing attestation")
    require(token(plan["protocol_sha256"]), "missing protocol digest")
    source = plan["source"]
    require(isinstance(source, str) and source.strip(), "missing source")
    known = build_registry(decisions, provenance)["datasets"]
    require(source.strip().casefold() not in {x["dataset"].casefold() for x in known},
            "previously scored source")
    require(isinstance(prior, list) and prior and all(map(token, prior)), "missing exclusion keys")
    seen = set(prior)
    sites = plan["site_counts"]
    require(isinstance(sites, dict) and sites and all(
        k.strip() and type(v) is int and v > 1 for k, v in sites.items()), "invalid site plan")
    groups = {site: [] for site in sites}
    for row in rows:
        key = row["key"]
        require(token(key) and key not in seen, "invalid, repeated or exposed patient")
        seen.add(key)
        require(row["site"] in groups, "unexpected site")
        groups[row["site"]].append(row)
    require(all(len(groups[s]) == n for s, n in sites.items()), "site count mismatch")
    require(membership(rows) == plan["membership_sha256"], "cohort changed")
    return groups


def metrics(y, scores, threshold):
    positive = scores >= threshold
    tp = int(np.sum(positive & (y == 1)))
    fp = int(np.sum(positive & (y == 0)))
    p = int(y.sum())
    n = len(y) - p
    return dict(sensitivity=tp / p, specificity=(n - fp) / n,
                auroc=float(roc_auc_score(y, scores)),
                auprc=float(average_precision_score(y, scores)),
                prevalence=p / len(y), brier=float(np.mean((scores - y) ** 2)),
                confusion_tn_fp_fn_tp=[n - fp, fp, p - tp, tp])


def review(plan, prior, rows, *, draws=1000):
    groups = preflight(plan, prior, rows)
    result = {}
    for site, panel in sorted(groups.items()):
        require(all(type(r["label"]) is int and r["label"] in (0, 1)
                    and type(r["score"]) in (int, float) and 0 <= r["score"] <= 1
                    for r in panel), "invalid label or probability")
        y = np.array([r["label"] for r in panel])
        scores = np.array([r["score"] for r in panel])
        strata = [np.flatnonzero(y == v) for v in (0, 1)]
        require(min(map(len, strata)) >= 2, "insufficient class support")
        m = metrics(y, scores, plan["threshold"])
        m["failures"] = assess(plan["original"], m)
        rng = np.random.default_rng(170)
        samples = []
        for _ in range(draws):
            idx = np.concatenate([rng.choice(a, len(a)) for a in strata])
            samples.append(metrics(y[idx], scores[idx], plan["threshold"]))
        m["stratified_ci95"] = {k: np.quantile([s[k] for s in samples], [.025, .975]).tolist()
                                for k in ("sensitivity", "specificity", "auroc", "auprc", "brier")}
        result[site] = m
    return dict(original=plan["original"], sha256=plan["sha256"], threshold=plan["threshold"],
                protocol_sha256=plan["protocol_sha256"], sites=result, draws=draws,
                status="NUMERICAL_FAILURE" if any(m["failures"] for m in result.values())
                else "REVIEW_REQUIRED")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("plan", "prior", "rows"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(review(*(json.loads(p.read_text(encoding="utf8"))
                              for p in (args.plan, args.prior, args.rows))), indent=2, allow_nan=False))
