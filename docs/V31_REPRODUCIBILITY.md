# V3.1 reproducibility

Run in a separate checkout based on 69e9f0d plus the V3.1 code, using the [V2.5 environments](V25_REPRODUCIBILITY.md). Preserve V3.1 evidence outside the working copy before any independent reproduction. Only use approved development caches. The survey script refuses to overwrite existing results. Do not use cycle L as a fresh confirmation set. Verify the four source digests against [the lock record](../ai/evaluation/v31/survey.json) before interpreting any reproduction.

```powershell
$cpu = 'D:\MedTwinAI-v2\env\Scripts\python.exe'
$gpu = 'D:\MedTwinAI-v21\gpu\Scripts\python.exe'
python -m scripts.v3_audit --originals
& $cpu -m scripts.v31_probes
& $cpu -m scripts.v31_shapley
& $cpu -m scripts.v31_study
& $gpu -m scripts.v31_ecg train
& $cpu -m scripts.v31_ecg report
& $cpu -m scripts.v31_temporal
& $cpu -m scripts.v31_survey
python -m scripts.v31_audit
.\.venv\Scripts\python.exe -m pytest backend/tests/test_v31.py backend/tests/test_v21_medication.py backend/tests/test_v3_encounter.py backend/tests/test_v25_transfer.py -q --disable-warnings
powershell.exe -NoProfile -File scripts/v3_demo.ps1
```

The browser runner requires npm ci and Chromium as described in [the demo guide](v3/README.md). Set V31_SCREENSHOTS=1 only in a disposable checkout to refresh the fictional screenshots. No protected data is required. GPU differences across devices and independent training variability remain unquantified.
