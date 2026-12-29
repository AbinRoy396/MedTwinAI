"""Synthetic served adapter contention and admission benchmark."""
from concurrent.futures import ThreadPoolExecutor
from statistics import mean, median, quantiles
from time import perf_counter
import json

from ai.diseases.models import HeartDiseaseModel
from ai.lazy_disease import LazyDiseaseModel, ModelBusy
from scripts.v5_lazy_benchmark import PAYLOAD


def run(factory=HeartDiseaseModel, worker_counts=(1,4,8,16)):
    adapter=LazyDiseaseModel.approved(factory,"heart-disease")
    expected=adapter.predict(PAYLOAD)
    result={}
    for workers in worker_counts:
        def call(_):
            start=perf_counter()
            try:
                actual=adapter.predict(PAYLOAD)
            except ModelBusy:
                return False,(perf_counter()-start)*1000
            if actual!=expected:
                raise ValueError("prediction drift")
            return True,(perf_counter()-start)*1000
        start=perf_counter()
        with ThreadPoolExecutor(workers) as pool:
            rows=list(pool.map(call,range(64)))
        elapsed=perf_counter()-start
        accepted=[time for ok,time in rows if ok]
        busy=[time for ok,time in rows if not ok]
        if not accepted:
            raise ValueError("no accepted workload")
        p=quantiles(accepted,n=100) if len(accepted)>1 else accepted*99
        result[str(workers)]=dict(requests=len(rows),accepted=len(accepted),busy=len(busy),
                                  accepted_per_second=len(accepted)/elapsed,
                                  mean_ms=mean(accepted),p50_ms=median(accepted),p95_ms=p[94],p99_ms=p[98],
                                  max_rejected_ms=max(busy,default=0.))
    return dict(scope="in-process synthetic CPU input; eight admissions; five-second lock wait",workloads=result)


if __name__=="__main__":
    print(json.dumps(run(),indent=2,allow_nan=False))
