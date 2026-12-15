"""Measure local artifact loading and in-process prediction on synthetic inputs."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import platform
from time import perf_counter, process_time
import tracemalloc

import numpy as np
from threadpoolctl import threadpool_limits

from ai.diseases.models import HeartDiseaseModel
from ai.model_artifacts import MODEL_ROOT


def main():
    sample = dict(age=54, sex=1, cp=2, trestbps=130, chol=220, fbs=0, restecg=0)

    def timed(callback):
        start = perf_counter()
        callback()
        return (perf_counter() - start) * 1000

    def run(_):
        return timed(lambda: model.predict(sample))

    def summarize(values):
        return dict(n=len(values), median_ms=float(np.median(values)),
                    p95_ms=float(np.quantile(values, .95)))

    with threadpool_limits(limits=1):
        loads = summarize([timed(HeartDiseaseModel) for _ in range(20)])
        model = HeartDiseaseModel()
        model.predict(sample)
        serial = summarize([run(i) for i in range(100)])
        start, cpu = perf_counter(), process_time()
        with ThreadPoolExecutor(max_workers=4) as pool:
            parallel = summarize(list(pool.map(run, range(100))))
        wall = perf_counter() - start
        cpu = process_time() - cpu
        tracemalloc.start()
        model.predict(sample)
        _, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

    filename = MODEL_ROOT / "heart_disease_benchmark.joblib"
    result = dict(platform=platform.platform(), python=platform.python_version(),
                  artifact_sha256=sha256(filename.read_bytes()).hexdigest(), loads=loads,
                  serial=serial, four_workers=parallel, four_worker_wall_seconds=wall,
                  four_worker_cpu_seconds=cpu, warm_single_request_python_peak_bytes=peak)
    Path("research/results/runtime.json").write_text(json.dumps(result, indent=2) + "\n",
                                                     encoding="utf-8")


if __name__ == "__main__":
    main()
