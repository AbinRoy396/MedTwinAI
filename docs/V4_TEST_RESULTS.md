# V4.0 test results

Local targeted suite passed 59 with one missing PyTorch skip. The optional artifact environment passed 13 including that check. Suites overlap. Clean offline synthetic test passed, as did the three-model batch parity check on 32 generated images. TypeScript, production build and six Playwright demonstrations passed. Original hashes 28/28 and prior fold hashes 30/30. [Current workflow results](https://github.com/AbinRoy396/MedTwinAI/pull/8/checks).

```powershell
.venv/Scripts/python.exe -m pytest backend/tests/test_v4_research.py backend/tests/test_v33.py backend/tests/test_v32.py backend/tests/test_v25_transfer.py backend/tests/test_v3_encounter.py backend/tests/test_security.py -q -rs --disable-warnings
$env:MEDTWIN_REAL_RESEARCH_ARTIFACT_TEST='1';$env:MEDTWIN_RESEARCH_ARTIFACT_ROOT='D:/MedTwinAI-phase22/artifacts';$env:MEDTWIN_RESEARCH_PHASE25_ROOT='D:/MedTwinAI-phase25/artifacts';.venv/Scripts/python.exe -c "import sys;sys.path.append('D:/MedTwinAI-v2/env/Lib/site-packages');import pytest;sys.exit(pytest.main(['backend/tests/test_phase26_workflows.py::test_all_approved_checkpoints_synthetic_replay','backend/tests/test_torch_artifacts.py','backend/tests/test_v33.py','-q','--disable-warnings']))"
powershell.exe -NoProfile -ExecutionPolicy Bypass -File scripts/v3_demo.ps1
```
