"""Measure scalar vs bounded vector inference including artifact checks."""
from dataclasses import asdict
import argparse
import json
import sys
from statistics import mean, median, quantiles
from time import perf_counter, process_time

import numpy as np
from ai.diseases.models import HeartDiseaseModel
from ai.lazy_disease import LazyDiseaseModel
from scripts.v5_lazy_benchmark import PAYLOAD


def equal(a, b):
    a, b = asdict(a), asdict(b)
    ca, cb = a.pop("top_contributors"), b.pop("top_contributors")
    return (a == b and [v["feature"] for v in ca] == [v["feature"] for v in cb]
            and np.allclose([v["value"] for v in ca], [v["value"] for v in cb], rtol=0, atol=1e-10))


def run():
    adapter = LazyDiseaseModel.approved(HeartDiseaseModel, "heart-disease")
    start = perf_counter()
    reference = adapter.predict(PAYLOAD)
    cold = (perf_counter()-start)*1000
    result = dict(scope="in-process CPU synthetic records", cold_ms=cold, workloads={})
    for size in (1, 8, 32, 64):
        rows = [dict(PAYLOAD, age=40+i%40) for i in range(size)]
        expected = [adapter.predict(row) for row in rows]
        for name, fn in (("scalar", lambda: [adapter.predict(row) for row in rows]),
                         ("batch", lambda: adapter.predict_batch(rows))):
            times, cpu = [], []
            for _ in range(20):
                start, start_cpu = perf_counter(), process_time()
                predictions = fn()
                times.append((perf_counter()-start)*1000)
                cpu.append((process_time()-start_cpu)*1000)
                if not all(equal(a, b) for a, b in zip(expected, predictions, strict=True)):
                    raise ValueError("prediction drift")
            p = quantiles(times, n=100)
            result["workloads"].setdefault(str(size), {})[name] = dict(
                n=20*size, mean_ms=mean(times), median_ms=median(times), p95_ms=p[94], p99_ms=p[98],
                mean_cpu_ms=mean(cpu), cases_per_second=1000*size/mean(times))
    return result


def peak_rss():
    if sys.platform != "win32":
        import resource
        rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return rss if sys.platform == "darwin" else rss*1024
    import ctypes
    from ctypes import wintypes
    class Counters(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD)] + [
            (name, ctypes.c_size_t) for name in (
                "peak", "working", "peak_paged", "paged", "peak_nonpaged",
                "nonpaged", "pagefile", "peak_pagefile")]
    counters = Counters()
    counters.size = ctypes.sizeof(counters)
    get_process = ctypes.windll.kernel32.GetCurrentProcess
    get_process.restype = wintypes.HANDLE
    read_counters = ctypes.windll.psapi.GetProcessMemoryInfo
    read_counters.argtypes = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD)
    if not read_counters(get_process(), ctypes.byref(counters), counters.size):
        raise OSError("Process memory unavailable")
    return counters.peak


def memory_only():
    adapter = LazyDiseaseModel.approved(HeartDiseaseModel, "heart-disease")
    before = peak_rss()
    adapter.predict(PAYLOAD)
    loaded = peak_rss()
    rows = [dict(PAYLOAD, age=40+i%40) for i in range(64)]
    adapter.predict_batch(rows)
    return dict(scope="process peak resident memory during one synthetic 64-case batch",
                before_bytes=before, first_inference_bytes=loaded, after_batch_bytes=peak_rss())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--memory-only", action="store_true")
    print(json.dumps(memory_only() if parser.parse_args().memory_only else run(),
                     indent=2, allow_nan=False))
