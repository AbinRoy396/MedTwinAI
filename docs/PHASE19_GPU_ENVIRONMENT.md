# Phase 19 GPU and ML environment

Windows Python 3.12.10. NVIDIA GeForce RTX 4050 Laptop GPU, 6,141 MiB reported VRAM, driver 621.24 and driver-reported CUDA 13.5. The D drive started with 137,174,413,312 free bytes. All data, environments and outputs are under `D:/MedTwinAI-phase19`, outside the repository. The backend's Python packages were kept separate.

The native driver probe passed. It created a CUDA context, allocated 4,194,304 bytes, filled device memory, copied one value back and checked it, then freed the allocation and released the context. Driver API reported 13050. Reproduce with `python -m scripts.phase19_gpu`. This checks driver operations independently of PyTorch.

## Install attempt and fallback

1. Created the dedicated environment using `py -3.12 -m venv D:/MedTwinAI-phase19/venv`.
2. Attempted `python -m pip --no-cache-dir install torch==2.7.1 --index-url https://download.pytorch.org/whl/cu128`. The official 3,273 MB wheel transfer stopped around 0.4 GB and failed the published hash check. The partial artifact was rejected. No integrity control was bypassed.
3. Used the official CPU wheels with `python -m pip --no-cache-dir install torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cpu`.
4. The separate CPU tabular environment used scikit-learn 1.7.2, pandas 2.2.3, Pillow 12.2.0, pydantic 2.10.6 and matplotlib 3.10.1. Freeze files alongside the local results give the resolved versions.

A working CUDA-enabled PyTorch package and tensor execution are still required before claiming GPU training readiness. The probe intentionally fails when explicitly requesting CUDA from a CPU-only build. No GPU training hours were used.

[Official PyTorch wheel instructions](https://pytorch.org/get-started/previous-versions/)

The CUDA probe in the ML environment returned `torch==2.7.1+cpu`, `torch.version.cuda=None` and `torch.cuda.is_available() == False`. The driver allocation still passed. No PyTorch CUDA tensor executed. Measured CPU imaging runs are in [the imaging report](PHASE19_FOUR_ORGAN_IMAGING.md).

## Phase 19 verification addendum

The measured native Windows driver details were: RTX 4050 Laptop GPU, 6,141 MiB VRAM, NVIDIA driver 621.24, `nvidia-smi` reporting CUDA 13.5, and CUDA Driver API 13.0. The independent driver test allocated, filled, read back, and freed 4 MiB successfully. This confirms driver-level access only. PyTorch remained `2.7.1+cpu` with torchvision `0.22.1+cpu`, `torch.version.cuda is None`, and `torch.cuda.is_available() is False`; no PyTorch CUDA tensor operation or GPU training was possible. GPU memory use by training was therefore zero.

The separate training environment and the OCR/runtime environment did not replace the repository backend environment. The CPU training dependency freeze is stored outside Git under `D:/MedTwinAI-phase19/results`; relevant versions include Python 3.12.10, PyTorch 2.7.1+cpu, torchvision 0.22.1+cpu, NumPy 2.5.4 in the Torch environment, pandas 2.2.3, Pillow 12.2.0, and scikit-learn 1.7.2. A separate tabular freeze reports NumPy 2.5.5. Results, source data, and checkpoints are also outside Git. The D: drive had 137,174,413,312 free bytes at the initial measurement and approximately 133.3 GB free after this bounded work.

Recheck commands from the isolated Windows environment:

```powershell
nvidia-smi
D:\MedTwinAI-phase19\venv\Scripts\python.exe -m scripts.phase19_gpu
D:\MedTwinAI-phase19\venv\Scripts\python.exe -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.is_available())"
```

The compatible CUDA wheel installation did not complete: the 3,273 MB official wheel transfer was truncated and failed its published hash check. The payload was rejected, not installed. Do not retry by weakening hash validation. Continue on CPU unless a complete official wheel can be obtained and verified.

## Linux OCR/backend test runtime

The WSL system interpreter remains Python 3.10.12. A separate stable CPython 3.12.10 runtime was installed under `/usr/local/share/medtwinai-phase19-python` with uv 0.13.12, and the isolated environment is `/usr/local/share/medtwinai-phase19-ocr312`. It uses FastAPI 0.115.0, Pydantic 2.9.0, pytest 8.3.3, SQLAlchemy 2.0.36, psycopg 3.2.3, Pillow 12.2.0, pypdf 7.2.0 and tesserocr 2.9.2. The tesserocr wheel reports its bundled Tesseract 5.5.1 runtime; system `tesseract --version` remains 4.1.1. This environment is for isolated Linux OCR/backend verification only and does not change the ML or backend Windows environments.

A separate non-root PostgreSQL 16.16 cluster was created under `/home/abinr/.local/share/medtwinai-phase19-postgres16`, listening only on `127.0.0.1:55447` and using a user-owned socket directory. It was stopped after testing. No Windows PostgreSQL access rules were left open; the Windows disposable cluster on port 55447 is also stopped.
