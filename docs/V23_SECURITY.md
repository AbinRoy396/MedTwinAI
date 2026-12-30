# V2.3 engineering scope

Backend audit covered 59 pins, GPU audit covered 23 of 25 and npm reported zero vulnerabilities. No known findings among scanned dependencies. The CUDA-local torch and torchvision builds remain outside scanner coverage. Preserve the patched environment. [Precision replay](../ai/evaluation/v23/precision.json) measured median float32 batches of 16.15 ms CPU and 1.02 ms GPU with peak CUDA allocation 63,366,656 bytes. Three negative hours crossed threshold between devices. This is a reproducibility check only.

Patient identity and event timing are checked before saving. Existing role and transaction boundaries remain. The waveform reader restricts paths and byte counts, checks SHA-256 and caches outside Git. Protect local cache and diagnostic logs under research retention controls. No new backup restoration, infrastructure hardening or complete logging review. API startup, RAM and frontend latency benchmarking remain outstanding.
