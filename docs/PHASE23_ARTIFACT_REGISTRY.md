# Phase 23 artifact and registry integrity

## Phase 22 offline research artifacts

The five Phase 22 artifacts were found outside Git, SHA-256 re-computed, deserialized, and run against their recorded held-out data without fitting:

| Task | External artifact | SHA-256 | Loader and output check |
|---|---|---|---|
| CKD | `D:\MedTwinAI-phase22\artifacts\phase22_ckd_extra_trees_leaf3.joblib` | `a05e4a646262e61a8c10aa28ca03d9ac6b86f44ceb2966fe5a1614351b67d7f5` | joblib load; ordered 24-feature contract; `(100, 2)` finite bounded probabilities |
| Diabetes 529 | `D:\MedTwinAI-phase22\artifacts\phase22_diabetes_529_extra_trees_leaf3.joblib` | `53cf4f1582f9e21161267f0aa0d661d51bd324497af04135427f10939c26d87b` | joblib load; ordered 16-feature contract; `(105, 2)` finite bounded probabilities |
| Liver | `D:\MedTwinAI-phase22\artifacts\phase22_liver_extra_trees_leaf3.joblib` | `a98361b63a409eb85efa7c9be42ec5db66d99c2c2cf67360f054d8b362b7fcbe` | joblib load; ordered 10-feature contract; `(143, 2)` finite bounded probabilities |
| ECG | `D:\MedTwinAI-phase22\artifacts\phase22_ecg.pt` | `fc6badf8e5720e83c84fe9f4c440e90f87b8e70ede4be4274e375a1a416bb9ef` | PyTorch weights-only load; strict state-dict match; CPU replay finite bounded scores |
| CXR | `D:\MedTwinAI-phase22\artifacts\phase22_cxr.pt` | `6621f59fcb3c8719ad990bf1d3652e26cb203a78e6897a65f76da658ed82690d` | PyTorch weights-only load; strict state-dict match; CPU replay finite bounded scores |

All five reproduced their run-log metrics, with absolute tolerance 1e-8 for CPU-vs-CUDA floating-point metric differences. Reproducible validation is implemented by [phase23_validate_artifacts.py](../scripts/phase23_validate_artifacts.py). It performs inference only; training is explicitly not performed.

## Active release registry

The loaded active registry has seven categories: heart, diabetes, CKD, liver, pneumonia, stroke and sepsis. None names a `phase22_*` artifact. The release manifest contains existing checked-in artifacts only. The new PTB-XL/CXR checkpoints are not interchangeable with the older API models and were not inserted into the manifest.

No registry status was changed. The real-data releases remain `candidate_unvalidated`; stroke and sepsis remain `synthetic_demo`. A successful file/hash/load check means technical integrity only, not a model being clinically ready.
