# V3.3 reproducibility

Run audits in the checkout. Reproduce studies only in an isolated fresh workspace with prior development caches and no pre-existing V3.3 outputs. The scripts intentionally refuse overwrite. CPU environment is the existing V2 environment. GPU uses PyTorch 2.14.1+cu130. V32 split seed 230, synthetic and stay resampling seed 330. No restricted inputs.

```powershell
python -m scripts.v3_audit --originals
python -m scripts.v32_audit --artifacts D:/MedTwinAI-v32/development
python -m scripts.v33_audit
.venv/Scripts/python.exe -m pytest backend/tests/test_v33.py backend/tests/test_v32.py backend/tests/test_v3_encounter.py backend/tests/test_v21_medication.py backend/tests/test_v25_transfer.py backend/tests/test_v31.py backend/tests/test_security.py -q --disable-warnings
$env:MEDTWIN_REAL_RESEARCH_ARTIFACT_TEST='1';$env:MEDTWIN_RESEARCH_ARTIFACT_ROOT='D:/MedTwinAI-phase22/artifacts';$env:MEDTWIN_RESEARCH_PHASE25_ROOT='D:/MedTwinAI-phase25/artifacts';.venv/Scripts/python.exe -c "import sys;sys.path.append('D:/MedTwinAI-v2/env/Lib/site-packages');import pytest;sys.exit(pytest.main(['backend/tests/test_phase26_workflows.py::test_all_approved_checkpoints_synthetic_replay','backend/tests/test_torch_artifacts.py','backend/tests/test_v33.py','-q','--disable-warnings']))"
```

Local results were 79 passed before adding the logit check, then 13 passed in the overlapping optional suite including that check. Do not sum. [PR checks](https://github.com/AbinRoy396/MedTwinAI/pull/8/checks).

```powershell
$cpu='D:/MedTwinAI-v2/env/Scripts/python.exe'
python -m scripts.v33_sources
& $cpu -m scripts.v33_rebuild
& $cpu -m scripts.v33_signals
& $cpu -m scripts.v33_curves
$env:CUBLAS_WORKSPACE_CONFIG=':4096:8'
D:/MedTwinAI-v21/gpu/Scripts/python.exe -m scripts.v33_batch
$env:PYTHONPATH='backend'
.venv/Scripts/python.exe -m scripts.v33_twin
```

sources.json is the initial raw archive audit. The final source utility emits eligible_rows.json with additional metadata exclusion counts.
