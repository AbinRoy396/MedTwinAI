# Phase 22 GPU and environment verification

## Observed hardware and environment

| Item | Phase 22 observation |
|---|---|
| GPU | NVIDIA GeForce RTX 4050 Laptop GPU |
| Driver | 621.24 |
| VRAM | 6,141 MiB total; 4,458 MiB free at final observation |
| CUDA driver capability | `nvidia-smi` advertises CUDA 13.5 |
| Isolated ML environment | `D:\MedTwinAI-phase21\venv`; kept separate from backend dependencies |
| Python | CPython 3.12.10 |
| PyTorch / torchvision | `2.12.0+cu132` / `0.27.0+cu132` |
| PyTorch CUDA runtime | 13.2 |
| scikit-learn / pandas / joblib | 1.7.2 / 2.2.3 / 1.6.0 |
| CUDA readiness | `torch.cuda.is_available()` returned `True`; a synchronized CUDA matrix multiplication produced finite values |
| Memory and disk at final sample | 23.78 GiB RAM visible, 4.00 GiB free; C: 5.79 GiB free; D: 119.15 GiB free |
| GPU stability sample | 47.43 °C, 3.70 W, 24% utilization at observation; no thermal, memory or stability failure occurred during the bounded runs |

## Runtime verification

The environment was invoked with:

```powershell
D:\MedTwinAI-phase21\venv\Scripts\python.exe -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available(), torch.cuda.get_device_name(0))"
D:\MedTwinAI-phase21\venv\Scripts\python.exe -c "import torch; a=torch.randn((512,512),device='cuda'); b=a@a; torch.cuda.synchronize(); print(b.shape, bool(torch.isfinite(b).all().item()), torch.cuda.memory_allocated()); del a,b; torch.cuda.empty_cache(); print(torch.cuda.memory_allocated())"
```

The observed tensor output shape was `(512, 512)` and was finite. PyTorch reported 10,616,832 allocated bytes during the operation and returned to the warmed-library baseline of 8,519,680 bytes after tensor deletion and `empty_cache()`. This is a measured nonzero library baseline, not a zero-allocation claim. A CPU tensor fallback was verified in Phase 21; Phase 22 tabular comparisons also ran on CPU in this environment.

Package versions and the original install command remain recorded in `D:\MedTwinAI-phase21\reports\requirements-lock.txt` and [Phase 21 GPU environment](PHASE21_GPU_ENVIRONMENT.md). No backend environment was overwritten. C: had 5.79 GiB free and D: had 119.15 GiB free. No new dataset acquisition was selected or attempted in this verification phase; any later permitted small download should target D: and still satisfy source, license, cumulative-size and remaining-space requirements.

## Measured Phase 22 GPU jobs

The ECG and CXR jobs ran sequentially using eight epochs each, seed 1907, batch size 32, and the existing Phase 19 script. Neither job ran concurrently with the other.

| Experiment | Fit/evaluation | Wall time | Peak allocated VRAM | Checkpoint SHA-256 |
|---|---:|---:|---:|---|
| PTB-XL compact ECG | 0.622 s | 2.889 s | 22,775,296 bytes | `fc6badf8e5720e83c84fe9f4c440e90f87b8e70ede4be4274e375a1a416bb9ef` |
| Pediatric PneumoniaMNIST CXR | 3.877 s | 6.697 s | 22,146,560 bytes | `6621f59fcb3c8719ad990bf1d3652e26cb203a78e6897a65f76da658ed82690d` |

Both new checkpoints were loaded on CPU using strict state-dictionary matching and produced finite `(1, 1)` outputs for synthetic inputs of the required shapes. CUDA execution confirms hardware readiness for these bounded experiments; it does not establish model readiness or clinical validity.
