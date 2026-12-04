# Phase 22 experiment reproducibility record

## Software and random seeds

- Tabular experiments: Windows CPython 3.12.10, PyTorch environment unused for fitting, scikit-learn 1.7.2, pandas 2.2.3, joblib 1.6.0; run on CPU.
- Imaging experiments: Windows CPython 3.12.10, PyTorch 2.12.0+cu132, CUDA runtime 13.2, RTX 4050, seed 1907.
- Tabular model seed: 2201. CKD and ILPD split seed: 2201. Diabetes reuses the exact Phase 21 grouped split with split seed 2101 and model seed 2201.
- Training and evaluation implementations: [phase22_tabular.py](../scripts/phase22_tabular.py) and [phase19_imaging.py](../scripts/phase19_imaging.py).

## Commands used

```powershell
$env:PYTHONPATH = 'D:\New folder\MedTwinAI'
$python = 'D:\MedTwinAI-phase21\venv\Scripts\python.exe'
& $python 'D:\New folder\MedTwinAI\scripts\phase22_tabular.py' ckd 'D:\MedTwinAI-phase19\data' 'D:\MedTwinAI-phase22\artifacts'
& $python 'D:\New folder\MedTwinAI\scripts\phase22_tabular.py' liver 'D:\MedTwinAI-phase19\data' 'D:\MedTwinAI-phase22\artifacts'
& $python 'D:\New folder\MedTwinAI\scripts\phase22_tabular.py' diabetes_529 'D:\MedTwinAI-phase21\data' 'D:\MedTwinAI-phase22\artifacts'
& $python 'D:\New folder\MedTwinAI\scripts\phase19_imaging.py' ecg 'D:\MedTwinAI-phase19\data\ptbxl\benchmark-subset-v1.npz' 'D:\MedTwinAI-phase22\artifacts\phase22_ecg.pt' --device cuda --epochs 8
& $python 'D:\New folder\MedTwinAI\scripts\phase19_imaging.py' cxr 'D:\MedTwinAI-phase19\data\pneumoniamnist.npz' 'D:\MedTwinAI-phase22\artifacts\phase22_cxr.pt' --device cuda --epochs 8
```

Run JSON is stored under `D:\MedTwinAI-phase22\metrics`; checkpoints are under `D:\MedTwinAI-phase22\artifacts`. Neither path is inside Git. Original Phase 19/21 datasets and outputs were not altered. The CPU diabetes job was rerun once after correcting its recorded split seed; the final log records the true seed and regenerated checkpoint hash. The ECG and CXR runs were the planned Phase 22 GPU repetitions.

| Run | Split and model-selection policy | Wall / fit time | Artifact |
|---|---|---:|---|
| CKD | 200/100/100, duplicate-screened, seed 2201; validation balanced accuracy/sensitivity/specificity/Brier; threshold selected on validation | 5.501 s total | `phase22_ckd_extra_trees_leaf3.joblib`, `a05e4a646262e61a8c10aa28ca03d9ac6b86f44ceb2966fe5a1614351b67d7f5` |
| Diabetes 529 | 298/117/105, exact feature groups held together; split seed 2101, model seed 2201 | 7.495 s total | `phase22_diabetes_529_extra_trees_leaf3.joblib`, `53cf4f1582f9e21161267f0aa0d661d51bd324497af04135427f10939c26d87b` |
| Liver | 284/143/143 after 13 exact duplicates removed; seed 2201 | 5.944 s total | `phase22_liver_extra_trees_leaf3.joblib`, `a98361b63a409eb85efa7c9be42ec5db66d99c2c2cf67360f054d8b362b7fcbe` |
| ECG | Existing fixed PTB-XL patient-grouped 128/40/48 split; validation AUROC checkpoint selection | 2.889 s wall / .622 s fit and evaluation | `phase22_ecg.pt`, `fc6badf8e5720e83c84fe9f4c440e90f87b8e70ede4be4274e375a1a416bb9ef` |
| CXR | Existing official filtered split 4,708/393/449; validation AUROC checkpoint selection | 6.697 s wall / 3.877 s fit and evaluation | `phase22_cxr.pt`, `6621f59fcb3c8719ad990bf1d3652e26cb203a78e6897a65f76da658ed82690d` |

The seeded GPU script is not bitwise deterministic on this runtime; Phase 21 already recorded the deterministic-algorithm limitation. Phase 22 metrics differ slightly from Phase 21 despite the same source partitions and seed. Report the measured outputs, not an exact-reproduction claim.
