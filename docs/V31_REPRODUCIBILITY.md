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

## Computational checks

Run the GPU interpreter with `-m scripts.v31_gradient` for a deterministic synthetic batch of 16 per checkpoint. After a warmup, median time over 20 runs including host score retrieval was 1.56 ms CPU and 0.86 ms GPU for 25, and 1.83 ms CPU and 0.43 ms GPU for 26. No .50 crossings occurred across devices. Maximum probability differences were 2.38e-7 and 1.19e-7 respectively. These measurements exclude loading, data ingestion and web requests.

The training command selects CPU if CUDA is unavailable. A ten-array synthetic smoke run verified all five CPU folds and a 3 by 10 output after closing the input archive and converting double arrays to float32. CPU outputs are saved separately in aug_cpu.npy. The historical report command reads only aug.npy. Do not substitute the CPU file for the GPU experiment. Existing output arrays cannot be replaced by training. Survey file hashes were pinned after acquisition for subsequent reproductions.
