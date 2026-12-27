"""Measure loopback ASGI catalogue traffic without accessing artifact directories."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from app import research_routes as routes


def run():
    with patch.dict(os.environ):
        for key in list(os.environ):
            if key.startswith("MEDTWIN_RESEARCH_"):
                del os.environ[key]
        app = FastAPI()
        app.include_router(routes.build_research_router(routes.ResearchModels(enabled=False)))
        app.dependency_overrides[routes.workspace.authorize] = lambda: None
        with TestClient(app, base_url="http://127.0.0.1", client=("127.0.0.1", 9000)) as client:
            def task(_):
                start = perf_counter()
                response = client.get("/research/models")
                response.raise_for_status()
                if response.content != baseline:
                    raise ValueError("catalogue changed during replay")
                return 1000*(perf_counter()-start)

            start = perf_counter()
            response = client.get("/research/models")
            response.raise_for_status()
            baseline = response.content
            report = dict(cold_ms=1000*(perf_counter()-start), workloads=[])
            for workers in (1, 4, 8):
                start = perf_counter()
                with ThreadPoolExecutor(workers) as pool:
                    timings = list(pool.map(task, range(500)))
                duration = perf_counter()-start
                p = quantiles(timings, n=100)
                report["workloads"].append(dict(workers=workers, requests=len(timings),
                    requests_per_second=len(timings)/duration, p50_ms=p[49], p95_ms=p[94],
                    p99_ms=p[98], max_ms=max(timings)))
            return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, allow_nan=False))
