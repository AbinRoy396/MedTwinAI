"""Synthetic CPU adapter initialization and latency benchmark."""
from concurrent.futures import ThreadPoolExecutor
import json
from statistics import mean, median, quantiles
from time import perf_counter
import tracemalloc

from ai.diseases.models import (HeartDiseaseModel, DiabetesModel, CKDModel,
    PneumoniaModel, StrokeRiskModel, SepsisModel, LiverDiseaseModel)
from ai.lazy_disease import LazyDiseaseModel

FACTORIES = (HeartDiseaseModel, DiabetesModel, CKDModel, PneumoniaModel,
             StrokeRiskModel, SepsisModel, LiverDiseaseModel)
PAYLOAD = dict(age=62, cp=0, thal=2, restecg=0, trestbps=158, oldpeak=1.2,
               chol=245, fbs=0, sex=1, thalach=160, exang=0, slope=1, ca=0)


def measure(factory):
    tracemalloc.start()
    start = perf_counter()
    models = [factory(cls) for cls in FACTORIES]
    initial = perf_counter()-start
    _, initial_peak = tracemalloc.get_traced_memory()
    start = perf_counter()
    expected = models[0].predict(PAYLOAD)
    cold = perf_counter()-start
    _, first_peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    loads = []
    for workers in (1, 4, 8):
        def task(_):
            start = perf_counter()
            result = models[0].predict(PAYLOAD)
            if result != expected:
                raise ValueError("output drift")
            return 1000*(perf_counter()-start)
        start = perf_counter()
        with ThreadPoolExecutor(workers) as pool:
            times = list(pool.map(task, range(120)))
        duration = perf_counter()-start
        p = quantiles(times, n=100)
        loads.append(dict(workers=workers, n=len(times), mean_ms=mean(times),
                          median_ms=median(times), p95_ms=p[94], p99_ms=p[98],
                          requests_per_second=len(times)/duration))
    return dict(initial_ms=initial*1000, first_prediction_ms=cold*1000,
                initial_peak_python_bytes=initial_peak, first_peak_python_bytes=first_peak,
                concurrent=loads)


if __name__ == "__main__":
    print(json.dumps({"scope":"in-process synthetic CPU, tracemalloc Python allocations",
                      "eager":measure(lambda constructor: constructor()),
                      "lazy":measure(LazyDiseaseModel)}, indent=2, allow_nan=False))
