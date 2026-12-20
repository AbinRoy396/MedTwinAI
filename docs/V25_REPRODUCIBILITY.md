# Execution in a disposable checkout

Use the V2 CPU and V2.1 GPU environments from [prior setup](V24_REPRODUCIBILITY.md). Create D:/MedTwinAI-v25 outside Git. Private arrays must stay local. Never run restricted intake here.

```powershell
$cpu="D:/MedTwinAI-v2/env/Scripts/python.exe"
$gpu="D:/MedTwinAI-v21/gpu/Scripts/python.exe"
& $cpu -m scripts.v25_audit
& $cpu -m scripts.v25_transport
& $cpu -m scripts.v25_study
& $cpu -m scripts.v25_ecg prepare
& $gpu -m scripts.v25_ecg train
& $cpu -m scripts.v25_ecg report
& $gpu -m scripts.v25_precision
& $cpu -m scripts.v25_figures
python -m scripts.v25_tables
python -m pytest backend/tests -q -rs --disable-warnings
python -m pytest backend/tests/test_v25_transfer.py backend/tests/test_v24_vindr.py -q --disable-warnings
uvx pip-audit --disable-pip --no-deps -r backend/requirements-v168.txt
uvx pip-audit --disable-pip --no-deps -r ai/evaluation/v21/gpu-lock.txt
Set-Location frontend
npx.cmd tsc --noEmit --incremental false
npm.cmd run build
npm.cmd audit --json
$env:ECG_COMPONENT_SERVER="1"
$env:MEDTWIN_WEB_URL="http://127.0.0.1:3378"
$env:V25_SCREENSHOTS="1"
npx.cmd playwright test e2e/ecg.spec.ts e2e/medication-screen.spec.ts e2e/twin.spec.ts --workers=1
```

Clean Python 3.12 replay with numpy 2.2.3 and scipy 1.18.1 initially failed on an unnecessary torch import. Isolated the metrics helper and reproduced architectures.json byte-for-byte from saved arrays. No clean retraining claim. Precision replay toggled TF32 jointly for matrix multiplication and cuDNN. Enabled yielded three flips with maximum absolute deviation .000119. Disabled yielded zero flips with maximum deviation .00000111. Disabling cuDNN as well yielded zero with .000000067. Freeze device, library, dtype, TF32 and threshold before confirmation. No production change.

No known findings across 59 backend and 23 covered GPU pins or npm. Exact CUDA local versions skipped. Separate upstream torch 2.14.1 and torchvision 0.29.1 advisory scans found none. Local builds remain unassessed. No local Docker CLI. Authenticated database and backup verification use CI.
