# V4.0 reproducibility

Use the trusted checkout and approved artifact host. The [environment ledger](../ai/evaluation/v39/development.json) describes the tabular runtime. Keep existing data separate. For new runs use a disposable checkout without pre-existing generated study JSON at the target paths. Producers refuse overwrites. The source is the previously cached 519.zip with its recorded digest. Run as separate PowerShell commands from repository root.

```powershell
python -m scripts.v39_evidence
python -m scripts.v3_audit --originals
python -m scripts.v32_audit --artifacts D:/MedTwinAI-v32/development
$cpu='D:/MedTwinAI-v2/env/Scripts/python.exe'
& $cpu -m scripts.v34_batch
& $cpu -m scripts.v35_horizon
& $cpu -m scripts.v36_compare
$env:PYTHONPATH='backend'
.venv/Scripts/python.exe -m scripts.v37_forecast
$env:CUBLAS_WORKSPACE_CONFIG=':4096:8';D:/MedTwinAI-v21/gpu/Scripts/python.exe -m scripts.v38_stability
```

Clean offline self-test only, with Python 3.12.

```powershell
python -m venv D:/MedTwinAI-v3/clean4
D:/MedTwinAI-v3/clean4/Scripts/python.exe -m pip install numpy==1.26.4 pillow==11.3.0 pydicom==3.0.2
powershell.exe -NoProfile -ExecutionPolicy Bypass -File ./scripts/Invoke-V34VinDrEvaluation.ps1 -Stage SelfTest -Python D:/MedTwinAI-v3/clean4/Scripts/python.exe
```
