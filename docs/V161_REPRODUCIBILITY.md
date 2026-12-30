# v1.6.1 reproducibility

## Environment

Release joblib artifacts were inspected in the recovered Python 3.12 environment (`D:\MedTwinAI-phase19\venv`; Python 3.12.10, NumPy 2.5.4, scikit-learn 1.7.2, joblib 1.6.0, PyTorch 2.7.1+cpu). The compatible backend test environment is `D:\MedTwinAI-phase19\backend-test-venv` (Python 3.12, FastAPI 0.115, NumPy 2.5.5, sklearn 1.7.2). The original release artifacts were not modified. Hashes are present per model in `ai/evaluation/v161_all_model_results.json`.

## Commands

```powershell
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.v16_validate_models --all
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.v16_validate_models --model stroke
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.v16_validate_models --model sepsis
& 'D:\MedTwinAI-phase19\venv\Scripts\python.exe' -m scripts.v16_validate_models --model medication_ddi
& 'D:\MedTwinAI-phase19\backend-test-venv\Scripts\python.exe' scripts/evaluate_medication_rules_and_simulation.py --json-output ai/evaluation/v161_medication_twin_synthetic.json
$env:PYTHONPATH='.;backend'; & 'D:\MedTwinAI-phase19\backend-test-venv\Scripts\python.exe' scripts/evaluate_twin.py
```

The coordinator intentionally exits nonzero while selected predictive entries are BLOCKED/FAIL. It performs an artifact probe and any available matching replay; it does not infer a PASS from load-only checks. The `medication_ddi` selector returns that model's explicit blocked status until independently labeled data and an applicable replay exist. Synthetic rule and simulator outputs are separately recorded in `v161_medication_twin_synthetic.json`.

## Checksums

The original release artifact SHA-256 values are individually recorded in the JSON/CSV inventory. The synthetic scenario file SHA-256 is `07e57a07866129f4773922b931987f72d7cc3f67fa25dcc2d1b61df591584c53`. Private/credentialed source datasets and their row-level identifiers remain outside Git. Historical model replays retain their source/split hashes in the v1.6 evidence files. No restricted records are copied into this repository.
