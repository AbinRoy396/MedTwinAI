"""Prespecified retrospective restriction of the frozen Phase 25 sepsis holdout."""
from dataclasses import replace
import json

import numpy as np
from threadpoolctl import threadpool_limits

from ai.model_artifacts import load_verified_joblib
from ai.research_registry import load_research_registry
from scripts.phase25_train_sepsis import ROOT, combine, confidence, load_records, metrics


def evaluate():
    records, _ = load_records(ROOT)
    scope = json.loads((ROOT / "manifests/sepsis-splits.json").read_text())["test"]
    by_id = {row.patient: row for row in records}
    holdout = [by_id[key] for key in scope]
    artifact = load_research_registry()["models"]["sepsis_research_v1"]["artifact"]
    fixed = load_verified_joblib(ROOT / "artifacts/sepsis" / artifact["filename"],
                                 deployment_digest=artifact["sha256"])
    cohort, ambiguous, removed = [], 0, 0
    for row in holdout:
        positive = np.flatnonzero(row.target)
        if len(positive) and positive[0] == 0:
            ambiguous += 1
            continue
        # The first 1 corresponds to onset minus six hours if observed after
        # at least one negative label. Exclude the inferred onset and later.
        end = min(len(row.target), int(positive[0])+6) if len(positive) else len(row.target)
        removed += len(row.target)-end
        cohort.append(replace(row, features=row.features[:end], target=row.target[:end]))
    with threadpool_limits(1):
        x, y = combine(holdout)
        original = metrics(y, fixed["model"].predict_proba(x)[:, 1], fixed["threshold"])
        x, y = combine(cohort)
        scores = fixed["model"].predict_proba(x)[:, 1]
        intervals = confidence(cohort, y, scores, fixed["threshold"])
    probes = {}
    for threshold in (.5, fixed["threshold"], .75):
        result = metrics(y, scores, threshold)
        flags = np.split(scores >= threshold, np.cumsum([len(row.target) for row in cohort])[:-1])
        positive = [bool(alert[row.target == 1].any()) for row, alert in zip(cohort, flags) if row.target.any()]
        fp = result["confusion"][0][1]
        probes[str(threshold)] = {**result, "positive_patients": len(positive), "patients_detected": sum(positive),
                                  "false_alert_hours_per_24_negative_hours": fp * 24 / int((y == 0).sum())}
    return {"original": original, "retained_patients": len(cohort), "boundary_ambiguous_excluded": ambiguous,
            "inferred_onset_and_later_hours_removed": removed, "fixed_cutoff": fixed["threshold"],
            "thresholds_descriptive_only": probes, "patient_bootstrap_95": intervals}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
