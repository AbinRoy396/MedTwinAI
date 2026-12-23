# v1.6 reproducibility

The recovered working directory is the project checkout on branch `feature/v16-independent-validation`, initially at `2aeee7c3bd01014dd44bf64e794ec713dddffbd7`. Private public-use datasets and research checkpoints remain outside Git under `D:\MedTwinAI-v15`, `D:\MedTwinAI-phase19`, `D:\MedTwinAI-phase21`, `D:\MedTwinAI-phase22`, and `D:\MedTwinAI-phase25`.

Use the recovered Python 3.12 environment at `D:\MedTwinAI-phase19\venv` (Python 3.12.10, NumPy 2.5.4, scikit-learn 1.7.2, joblib 1.6.0, PyTorch 2.7.1+cpu). The Python 3.10 environment cannot deserialize two release joblib artifacts.

The coordinator supports whole-inventory and individual task runs. It records each command's stdout/stderr and traceback in `tmp/v16-*.log`, exports status, and exits nonzero if any selected model remains blocked or fails:

```powershell
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.v16_validate_models --all
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.v16_validate_models --model stroke
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.v16_validate_models --model sepsis
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.v16_validate_models --model heart
```

```powershell
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.v16_artifact_probe
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.phase23_validate_artifacts `
  --phase19-data 'D:\MedTwinAI-phase19\data' `
  --phase21-data 'D:\MedTwinAI-phase21\data' `
  --artifacts 'D:\MedTwinAI-phase22\artifacts' `
  --metrics 'D:\MedTwinAI-phase22\metrics' `
  --output 'ai/evaluation/v16_phase22_replay.json'
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.v16_replay_phase25 `
  --research-root 'D:\MedTwinAI-phase25'
& 'D:\New folder\MedTwinAI\.venv-python310\Scripts\python.exe' -m scripts.v15_verify 'D:\MedTwinAI-v15'
& 'D:\New folder\MedTwinAI\.venv-python310\Scripts\python.exe' -m scripts.v16_stroke_compare `
  --data-root 'D:\MedTwinAI-v15' `
  --output 'ai/evaluation/v16_stroke_comparison.json'
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.v16_export_inventory
```

The independently replayed public release datasets can be supplied from local cache files without network access:

```powershell
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.replay_uci_tabular_benchmarks `
  --diabetes 'C:\Users\abinr\AppData\Local\Temp\medtwin-eval-sources\diabetes.arff' `
  --ckd 'D:\MedTwinAI-phase19\data\ckd.csv' `
  --liver 'D:\MedTwinAI-phase19\data\ilpd.csv' `
  --output 'ai/evaluation/v16_release_public_tabular.json'
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.replay_heart_site_benchmark `
  --source-dir 'C:\Users\abinr\AppData\Local\Temp\medtwin-eval-sources' `
  --output 'ai/evaluation/v16_release_heart.json'
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.replay_pneumonia_benchmark `
  --local 'D:\MedTwinAI-phase19\data\pneumoniamnist.npz' `
  --output 'ai/evaluation/v16_release_pneumonia.json'
```

The Phase 22 validator does inference only, checks dataset and artifact checksums, uses the recorded split and feature order, and compares independently recalculated metrics to the saved run record. The Phase 25 validator loads original saved artifacts and replays against original saved holdout inputs; it matches scores to the saved score vectors before recalculating metrics from original test labels. The v1.5 verifier rebuilds probabilities from original saved parameters and recovered source records. The stroke comparison script selects estimators/thresholds on train/validation only, then evaluates one candidate on the untouched test set.

`v16_artifact_probe.json`, `v16_phase22_replay.json`, `v16_phase25_replay.json`, `v16_stroke_comparison.json`, and `v16_all_model_results.{json,csv}` are generated evidence. The complete NHANES and PhysioNet subject files and external offline checkpoints are not copied into the repository.
