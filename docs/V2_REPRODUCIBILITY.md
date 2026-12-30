# V2 reproduction and local test record

Windows Python 3.12.10, Node 26.13.0, 25,534,783,488 bytes RAM, 63,497,453,568 bytes initially free on D, RTX 4050 Laptop 6141 MiB, driver 621.24. Use a clean checkout and isolated research machine with prior authorized caches, checkpoint paths and manifests listed in [v170](V170_MASTER_PROGRESS.md). Do not copy protected data into Git. CPU dependencies use [the existing pins](../backend/requirements-v168.txt). The [fresh run](../ai/evaluation/v2/replay.json) records versions, source digests and scores compared to the archive. Rebuild in a fresh workspace to avoid overwriting experiment outputs. The local offline wheel cache is required for offline sync. Missing or changed inputs should stop reproduction.

From the root in PowerShell, use the following commands. The prior GPU environment was retained for historical comparisons only. Review the security note before running GPU code.

```powershell
$d='D:/MedTwinAI-v2'
$p="$d/env/Scripts/python.exe"
uv venv --python 3.12 "$d/env"
uv pip sync --offline --python $p backend/requirements-v168.txt
uv pip check --python $p
uvx pip-audit --disable-pip --no-deps -r backend/requirements-v168.txt -f json -o "$d/research.json"
npm.cmd audit --prefix frontend --audit-level=high
& $p -m scripts.v170_evidence_gate
& $p -c "from scripts import v163 as b,v163_run as r;b.PRIVATE=r.PRIVATE=b.BASE/'MedTwinAI-v2'/'replay';b.OUT=r.OUT=b.PRIVATE/'baseline';r.run()"
python -m scripts.v2_replay
& $p -m scripts.v2_matrix
& $p -m scripts.v2_development
& $p -m scripts.v2_reduction
& $p -m scripts.v2_figure
python -m pytest backend/tests -q -rs --disable-warnings
```

For data and study modules use [catalog commands](V2_DATASET_REGISTER.md) and [offline commands](V2_STUDIES.md) before rendering figures. For TypeScript, build and Chromium see [twin verification](V2_TWIN.md). No new installation on a separate clean Windows host was performed. Cloud container checks are reported on [PR 8](https://github.com/AbinRoy396/MedTwinAI/pull/8).

## Dependencies and security

59 packages checked in the fresh environment. No known vulnerabilities reported by the pinned CPU audit or npm. The prior GPU overlay corrected filelock and setuptools but scanner coverage excluded CUDA wheels. This cycle checked corresponding upstream versions separately using a copy of the freeze without local build suffixes. This identified [PYSEC-2025-194](https://github.com/advisories/GHSA-rrmf-rvhw-rf47) against torch 2.12.0. The advisory concerns TorchScript compilation. Do not run untrusted code or artifacts. No direct torch.jit.script use was found by git grep in scripts or backend. This does not prove safety. Quarantine the historical GPU environment from application use. Validate a compatible patched torch/vision pair at or above the reported torch fix 2.13.0 against frozen outputs before replacing that environment. The exact CUDA builds remain unassessed. No shared installation was modified.

```powershell
$env:PYTHONPATH="D:/MedTwinAI-v170/overlay"
D:/MedTwinAI-phase21/venv/Scripts/python.exe -m scripts.v2_precision
(Get-Content D:/MedTwinAI-v170/overlay.txt) -replace '\+cu132','' | Set-Content "$d/base.txt" -Encoding ascii
uvx pip-audit --disable-pip --no-deps -r "$d/base.txt" -f json -o "$d/audit.json"
```

The full local backend recorded 727 passed, 119 skipped, 2,526 warnings. [Skip reasons with counts](../ai/evaluation/v2/local_skips.json) include disposable PostgreSQL, authentication, POSIX isolation, OCR, trusted offline artifacts and browser opt-ins. The earlier run before the four matrix tests had 723 passes. Two optional PyTorch tests skipped in the default interpreter. A mixed-environment run exposed a legacy SHAP import incompatible with NumPy 2 (one failure, six passes). The isolated test overlay below gave seven passes and four warnings. Do not add these overlapping counts to the full suite.

```powershell
uv pip install --python $p --target "$d/testing" --no-deps shap==0.54.1 slicer==0.0.8
$env:PYTHONPATH="$d/testing;$d/env/Lib/site-packages"
python -m pytest backend/tests/test_torch_artifacts.py backend/tests/test_phase19_research.py -q -rs --disable-warnings
```

The test overlay relies on the existing backend interpreter for test dependencies. Research-only comparisons keep runtime approvals unchanged. Local skips are not counted as passes. No external security certification, regulator review or clinician sign-off is implied.

### Container working directory check

Reproduced a missing manifest when loading the intake tool from backend, the Docker working directory. Resolved the root from the script path and retained repository-relative fingerprint keys. From backend with the repository on PYTHONPATH, python -m pytest tests/test_v2_data.py tests/test_v2_matrix.py -q --disable-warnings passed 14 tests including a new arbitrary-working-directory regression. The 727-pass local run predates this extra test.
