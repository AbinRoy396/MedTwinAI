# V2.1 reproduction and verification

Run from the repository root on Windows with Python 3.12 and the authorized source caches in [V2 reproduction](V2_REPRODUCIBILITY.md). Keep private materials outside Git. Preserve previous outputs. Use a fresh research checkout when recreating evidence. The CPU environment is the isolated V2 environment with backend/requirements-v168.txt. The source comparator uses Windows tar for the nested UCI RAR and the existing heart cache under the user's temporary medtwin-eval-sources folder.

```powershell
$d="D:/MedTwinAI-v21"
$p="D:/MedTwinAI-v2/env/Scripts/python.exe"
python -m scripts.v21_sources
& $p -m scripts.v21_probe
& $p -m scripts.v21_index
python -m pytest backend/tests -q -rs --disable-warnings
Push-Location frontend
npx.cmd tsc --noEmit --incremental false
npm.cmd run build
npm.cmd audit --audit-level=high
Pop-Location
```

The intake format and command appear in [Table E](V21_REMAINING_BLOCKERS.md). Include no outcomes or identifiers in published artifacts. The probes use zero/one numeric fixtures at the model boundary, never reference patients or clinical claims. Weights are checked before deserialization.

## Isolated GPU remediation

[GHSA-rrmf-rvhw-rf47](https://github.com/advisories/GHSA-rrmf-rvhw-rf47) lists torch through 2.12.1 as affected and 2.13.0 as patched. Historical torch 2.12.0+cu132 remains isolated. The new environment uses torch 2.14.1+cu130 and torchvision 0.29.1+cu130 on the RTX 4050, without modifying the historical environment. Exact package versions are recorded in [gpu-lock.txt](../ai/evaluation/v21/gpu-lock.txt). Offline installation of common packages initially failed because the local cache lacked a required pin. Online resolution then succeeded.

```powershell
uv venv --python 3.12 "$d/gpu"
$g="$d/gpu/Scripts/python.exe"
uv pip install --python $g --index-url https://download.pytorch.org/whl/cu130 --no-deps torch==2.14.1+cu130 torchvision==0.29.1+cu130
Get-Content ai/evaluation/v21/gpu-lock.txt | Where-Object {$_ -notmatch '^(torch|torchvision)=='} | Set-Content "$d/common.txt" -Encoding ascii
uv pip install --python $g -r "$d/common.txt"
uv pip check --python $g
uv pip freeze --python $g | Set-Content "$d/freeze.txt" -Encoding ascii
uvx pip-audit --disable-pip --no-deps -r "$d/freeze.txt" -f json -o "$d/audit.json"
(Get-Content "$d/freeze.txt") -replace '\+cu130','' | Set-Content "$d/base.txt" -Encoding ascii
uvx pip-audit --disable-pip --no-deps -r "$d/base.txt" -f json -o "$d/upstream.json"
foreach($k in 'torch','torchvision'){curl.exe -fsSL "https://download.pytorch.org/whl/cu130/$k/" -o "$d/$k.html"}
python -m scripts.v21_wheels
& $g -m scripts.v21_gpu
```

The 25-package dependency check passed. pip-audit reported no known findings among packages it could check. It skipped the two CUDA-specific builds. A separate upstream-version scan found no advisories. This is not a complete binary vulnerability assessment. [Installed payload verification](../ai/evaluation/v21/cuda.json) matched 12,250 torch and 199 torchvision RECORD hashes and the CUDA NMS operator smoke check passed. The wheel check streams publisher archives, verifies SHA-256 against the official index and retains only digests and lengths. Installed RECORD integrity, publisher checksums and vulnerability scans answer different questions.

The [frozen GRU check](../ai/evaluation/v21/precision.json) verified the original private candidate checksum, cutoff, labels and stay lengths. Across 360 stays and ten repeated timed batches per configuration, GPU float32 matched the previous GPU decisions and still differed on three negative hours versus CPU float32. CPU and GPU float64 calls agreed, with maximum score delta 1.11e-16. These results do not validate the clinical endpoint.

## Software checks

Local medication checks initially passed seven tests. The first full run had 742 passed, 119 skipped and one failure. The historical v162 inventory caught an edit to its pinned training source. Restored that file exactly and put the adapter in ai/medication/verified_inference.py. A direct frozen-bundle smoke test confirmed withholding. Final local full suite recorded 743 passed, 119 skipped and 2,526 warnings. No assertion or skip policy was changed. TypeScript, production build and npm audit passed. See [PR 8](https://github.com/AbinRoy396/MedTwinAI/pull/8) for final CI and browser checks.

Direct publisher streams for torch (1,990,608,063 bytes) and torchvision (6,566,385 bytes) matched the two SHA-256 pins. See [wheel evidence](../ai/evaluation/v21/wheels.json). The 119 local skips matched the [V2 reason counts](../ai/evaluation/v2/local_skips.json). An initial standalone HTTP smoke setup correctly rejected JSON storage with default PostgreSQL authentication. Using the existing isolated test fixture, a synthetic request to /medications/intelligence with the real frozen bundles returned 503 and the withholding message. No server or persistent authentication setting was changed.
