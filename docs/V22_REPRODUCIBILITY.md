# Execution record
From the repository root with existing private caches and the environments in [progress](V22_MASTER_PROGRESS.md) run in PowerShell

```powershell
$cpu="D:/MedTwinAI-v2/env/Scripts/python.exe"
& $cpu -m scripts.v22_medication
& $cpu -m scripts.v22_development
& $cpu -m scripts.v22_perturb
D:/MedTwinAI-v21/gpu/Scripts/python.exe -c "from scripts.v2_precision import run;run('v22/precision.json')"
python -m pytest backend/tests -q -rs --disable-warnings
uvx pip-audit --disable-pip --no-deps -r backend/requirements-v168.txt
uvx pip-audit --disable-pip --no-deps -r ai/evaluation/v21/gpu-lock.txt
Set-Location frontend
npm.cmd audit --json
npx.cmd tsc --noEmit --incremental false
npm.cmd run build
$env:ECG_COMPONENT_SERVER="1"
$env:MEDTWIN_WEB_URL="http://127.0.0.1:3378"
$env:V22_SCREENSHOTS="1"
npx.cmd playwright test e2e/twin.spec.ts
```

Use a disposable checkout for replays. CPU and GPU float32 differed on three negative hours within .00000306 of threshold. Float64 decisions agreed. Preserve dtype and device in any future lock. No claim of binary identity.
