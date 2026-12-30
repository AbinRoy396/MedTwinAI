# Isolated development checkout

Seed 230 for matched ECG and outer folds, 231 inner and 240 imaging. CPU sklearn 1.7.2, NumPy 2.2.3 and SciPy 1.18.1. CUDA Torch 2.14.1+cu130. Precision replay again changed three negative hours across float32 devices. No selection from archived outcomes.

```powershell
D:/MedTwinAI-v2/env/Scripts/python.exe -m scripts.v24_study
D:/MedTwinAI-v2/env/Scripts/python.exe -m scripts.v24_figures
D:/MedTwinAI-v21/gpu/Scripts/python.exe -c "from scripts.v2_precision import run;run('v24/precision.json')"
python -m pytest backend/tests -q -rs --disable-warnings
python -m pytest backend/tests/test_v24_vindr.py backend/tests/test_v23_evidence.py backend/tests/test_v21_medication.py backend/tests/test_twin_simulation.py -q -rs --disable-warnings
uvx pip-audit --disable-pip --no-deps -r backend/requirements-v168.txt
uvx pip-audit --disable-pip --no-deps -r ai/evaluation/v21/gpu-lock.txt
Set-Location frontend
npm.cmd audit --json
npx.cmd tsc --noEmit --incremental false
npm.cmd run build
$env:ECG_COMPONENT_SERVER="1"
$env:MEDTWIN_WEB_URL="http://127.0.0.1:3378"
$env:V24_SCREENSHOTS="1"
npx.cmd playwright test e2e/twin.spec.ts
```

Use caches outside Git and a disposable checkout for replays. Tests using the optional V2 imaging overlay ran separately.
