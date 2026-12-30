# Execution

Use an isolated checkout with existing local development caches. No patient files belong in Git. Check access before running the bounded PhysioNet download. Replays write aggregate files into the checkout.

```powershell
$cpu="D:/MedTwinAI-v2/env/Scripts/python.exe"
& $cpu -m scripts.v23_intake
& $cpu -m scripts.v23_study
D:/MedTwinAI-v21/gpu/Scripts/python.exe -c "from scripts.v2_precision import run;run('v23/precision.json')"
python -m pytest backend/tests -q -rs --disable-warnings
uvx pip-audit --disable-pip --no-deps -r backend/requirements-v168.txt
uvx pip-audit --disable-pip --no-deps -r ai/evaluation/v21/gpu-lock.txt
Set-Location frontend
npm.cmd audit --json
npx.cmd tsc --noEmit --incremental false
npm.cmd run build
$env:ECG_COMPONENT_SERVER="1"
$env:MEDTWIN_WEB_URL="http://127.0.0.1:3378"
$env:V23_SCREENSHOTS="1"
npx.cmd playwright test e2e/twin.spec.ts
```

Optional test overlay from V2.2 ran backend/tests/test_torch_artifacts.py and backend/tests/test_phase19_research.py separately. Fixed seeds 230 and 231. Grouped calibration uses inner predictions within outer development folds. Patient keys are unavailable for some profiles. Do not use previously exposed panels for confirmation.
