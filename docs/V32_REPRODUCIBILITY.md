# V3.2 reproducibility

Run the first four commands in the existing checkout. The rest describe development in a clean isolated workspace with approved V3.1 input caches and empty V3.2 output paths. Existing JSON can cause studies to skip. Never remove evidence to force a run.

```powershell
python -X utf8 -m scripts.v3_audit --originals
python -X utf8 -m scripts.v32_audit --artifacts D:/MedTwinAI-v32/development
python -m unittest scripts.test_v32_lock
python -m scripts.v32_audit
$cpu='D:/MedTwinAI-v2/env/Scripts/python.exe'
& $cpu -m scripts.v32_tabular
$env:CUBLAS_WORKSPACE_CONFIG=':4096:8'
D:/MedTwinAI-v21/gpu/Scripts/python.exe -m scripts.v32_ecg
& $cpu -m scripts.v32_signals
& $cpu -m scripts.v32_transfer
& $cpu -m scripts.v32_figures
$env:PYTHONPATH='backend'
.venv/Scripts/python.exe -m scripts.v32_twin
```

Tabular outer/inner seeds 230/231, estimator seed 320. ECG seeds 320–324, torch 2.14.1+cu130. Hash verification does not establish byte-identical retraining across environments. Keep all fold bundles and scores outside Git.

Local combined run initially had 51 passes and two startup failures loading PCG64 from the fusion pickle. Fusion disabled in API. Rerun including the new 503 check passed 54 with 34 warnings. Separate synthetic reservation test passed.

```powershell
$env:MEDTWIN_REAL_RESEARCH_ARTIFACT_TEST='1'
$env:MEDTWIN_RESEARCH_ARTIFACT_ROOT='D:/MedTwinAI-phase22/artifacts'
$env:MEDTWIN_RESEARCH_PHASE25_ROOT='D:/MedTwinAI-phase25/artifacts'
.venv/Scripts/python.exe -c "import sys
sys.path.append('D:/MedTwinAI-v2/env/Lib/site-packages')
import pytest
sys.exit(pytest.main(['backend/tests/test_phase26_workflows.py::test_all_approved_checkpoints_synthetic_replay','backend/tests/test_torch_artifacts.py','backend/tests/test_phase19_research.py','backend/tests/test_v32.py','backend/tests/test_v31.py','backend/tests/test_v3_encounter.py','backend/tests/test_v21_medication.py','backend/tests/test_security.py::test_unvalidated_fusion_is_unavailable','-q','-rs','--disable-warnings']))"
```
