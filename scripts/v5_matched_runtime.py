"""Compare prior and combined preprocessing on the same pinned synthetic workload."""

import argparse
import json
from pathlib import Path
from time import perf_counter

from ai.diseases.models import DiseasePredictionResult, HeartDiseaseModel
from ai.lazy_disease import LazyDiseaseModel
from ai.research_binary_contract import binary_score
from scripts.v5_lazy_benchmark import PAYLOAD
from scripts.v5_queue_benchmark import run
from scripts.v5_release_batch_benchmark import equal, peak_rss


class PreviousHeartModel(HeartDiseaseModel):
    def predict(self, payload):
        score = binary_score(self.model.predict_proba(self._frame([payload])))
        positive = score >= self.threshold
        return DiseasePredictionResult(
            prediction=self.positive_label if positive else self.negative_label,
            confidence=round(100 * (score if positive else 1-score)),
            explanation="Contributors show changes in model log-odds relative to training reference values.",
            top_contributors=self.contributions(payload)[:4],
            recommendation="Review the benchmark result in the demo workflow.",
            decision_threshold=self.threshold,
        )


def measure():
    prior = PreviousHeartModel()
    current = HeartDiseaseModel()
    fixtures = [dict(PAYLOAD, age=age) for age in range(25, 85)]
    for row, actual in zip(fixtures, current.predict_batch(fixtures), strict=True):
        if not equal(prior.predict(row), actual):
            raise ValueError("Prediction drift from prior pipeline")
    adapter = LazyDiseaseModel.approved(HeartDiseaseModel, "heart-disease")
    adapter.predict(PAYLOAD)
    timings = {}
    for label, operation in (("registry_and_artifact", adapter.availability),
                             ("prior_pipeline", lambda: prior.predict(PAYLOAD)),
                             ("combined_pipeline", lambda: current.predict(PAYLOAD))):
        started = perf_counter()
        for _ in range(24):
            operation()
        timings[label] = (perf_counter()-started)*1000/24
    results = {"scope": "synthetic direct adapter calls; no database or HTTP serialization",
               "parity_profiles": len(fixtures), "profile_mean_ms": timings, "runs": {}}
    for label,factory in (("previous",PreviousHeartModel),("combined",HeartDiseaseModel)):
        results["runs"][label] = run(factory)
        results["runs"][label]["peak_process_rss_bytes"] = peak_rss()
    results["alternating_eight_worker_runs"] = [
        {"implementation":label, **run(factory, (8,))["workloads"]["8"]}
        for label, factory in (("combined",HeartDiseaseModel),("previous",PreviousHeartModel),
                               ("previous",PreviousHeartModel),("combined",HeartDiseaseModel),
                               ("combined",HeartDiseaseModel),("previous",PreviousHeartModel))
    ]
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    result = measure()
    with args.out.open("x",encoding="utf-8") as stream:
        json.dump(result,stream,indent=2,allow_nan=False)
