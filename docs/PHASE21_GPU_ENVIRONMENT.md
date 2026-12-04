# Phase 21 GPU environment and verification

## Hardware and isolated environment

| Item | Observed value |
|---|---|
| GPU | NVIDIA GeForce RTX 4050 Laptop GPU |
| Reported VRAM | 6,141 MiB |
| NVIDIA driver | 621.24 |
| `nvidia-smi` CUDA capability | 13.5 |
| Python | CPython 3.12.10, Windows |
| PyTorch / torchvision | `2.12.0+cu132` / `0.27.0+cu132` |
| PyTorch CUDA runtime | 13.2 |
| `torch.cuda.is_available()` | `True` |
| Environment | `D:\MedTwinAI-phase21\venv`, separate from backend and Phase 19 environments |
| Remaining D: space after setup and bounded runs | Approximately 127.9 GB |

The official CUDA wheels were installed without bypassing package integrity checks. Pip's temporary directory and cache were explicitly directed to the D: research workspace so the low-space C: drive was not used for the large wheel. The complete package freeze is outside Git at `D:\MedTwinAI-phase21\reports\requirements-lock.txt`.

```powershell
py -3.12 -m venv D:\MedTwinAI-phase21\venv
$env:TEMP = 'D:\MedTwinAI-phase21\tmp'
$env:TMP = $env:TEMP
$env:PIP_CACHE_DIR = 'D:\MedTwinAI-phase21\pip-cache'
D:\MedTwinAI-phase21\venv\Scripts\python.exe -m pip install --no-cache-dir torch==2.12.0 torchvision==0.27.0 --index-url https://download.pytorch.org/whl/cu132
D:\MedTwinAI-phase21\venv\Scripts\python.exe -m pip install --no-cache-dir pandas==2.2.3 scikit-learn==1.7.2 joblib==1.6.0 pydantic==2.10.6
D:\MedTwinAI-phase21\venv\Scripts\python.exe -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

Resolved versions used by the experiments: NumPy 2.5.4, pandas 2.2.3, scikit-learn 1.7.2, SciPy 1.18.1, joblib 1.6.0, and Pydantic 2.10.6. No backend environment was overwritten.

## CUDA tensor and memory verification

The Phase 21 environment executed a CUDA matrix multiplication using two 1,024 × 1,024 tensors. Synchronization completed and the result was finite. The observed PyTorch peak allocation was 21,102,592 bytes. After deleting tensors, collecting garbage, emptying the cache, and synchronizing, tensor allocation returned to the warmed-library baseline of 8,519,680 bytes; the CUDA allocator retained 20,971,520 reserved bytes. The nonzero baseline is recorded rather than described as zero. `nvidia-smi` after the probe reported 4,741 MiB free of 6,141 MiB.

An explicit CPU-device selection and CPU tensor operation also passed in the same CUDA-enabled environment. This verifies the CPU fallback path; it does not claim that CUDA-enabled PyTorch falls back automatically after runtime failures.

## Bounded GPU experiments

Two eight-epoch fits were run sequentially, not concurrently:

| Experiment | Device | Fit and evaluation | Peak allocated VRAM |
|---|---|---:|---:|
| PTB-XL compact ECG | RTX 4050 | 0.633 s | 22,775,296 bytes |
| Pediatric PneumoniaMNIST CXR | RTX 4050 | 3.745 s | 22,146,560 bytes |

These are measured local experiment times, not throughput or clinical readiness estimates. The full held-out metrics and checkpoint hashes are in [Phase 21 four-organ imaging](PHASE21_FOUR_ORGAN_IMAGING.md). Model weights remain offline and outside Git.

## Reproducibility caveat

The script uses fixed seeds and fixed source partitions, but repeated CUDA runs produced non-identical weights. ECG held-out classification metrics matched apart from a small Brier-score difference; CXR held-out metrics also varied slightly. Enabling `torch.use_deterministic_algorithms(True)` was attempted and rejected by PyTorch 2.12 CUDA with `adaptive_avg_pool2d_backward_cuda does not have a deterministic implementation`. That setting was removed rather than suppressing the error or claiming bitwise GPU reproducibility. Exact first and repeat run logs are in `D:\MedTwinAI-phase21\metrics`.

This GPU verification supersedes the Phase 19 CPU-only environment status for Phase 21 only. It does not change Phase 19's measured hardware history or authorize clinical inference.
