# V4.0 performance

Thirty warmed forward passes on eight synthetic inputs. Model 25 CPU .984 ms and GPU 1.264 ms per batch. Model 26 CPU 1.205 ms and GPU .572 ms. Zero threshold flips. Peak CUDA allocations 34,243,072 and 34,881,024 bytes. CUDA pooling backward lacked deterministic support. CPU attribution retained. Batch latency excludes application startup. No persistent patient cache.
