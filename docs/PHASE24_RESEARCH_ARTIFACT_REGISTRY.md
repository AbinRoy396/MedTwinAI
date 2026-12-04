# Phase 24 research artifact registry

## Registry boundary

[research_registry.json](../ai/models/research_registry.json) is a metadata-only inventory for five independently
verified Phase 22 checkpoints. It is intentionally separate from [the active release registry](../ai/models/registry.json)
and [release manifest](../ai/models/release_manifest.json). The catalogue's artifact root is supplied by
`MEDTWIN_RESEARCH_ARTIFACT_ROOT`; it contains no developer-specific absolute path and never opens or deserializes a
checkpoint.

All entries set `inference_enabled=false` and `clinical_ready=false`; the top-level clinical activation field is
false. The loader in [research_registry.py](../ai/research_registry.py) validates metadata, file-name safety,
digests and metric bounds only. It does not verify external file bytes at runtime. Actual file hashes, loadability
and test replay were checked separately in Phase 23.

## Registered artifacts

| Research task | External artifact | SHA-256 | Held-out accuracy / AUROC / AUPRC | Device |
|---|---|---|---|---|
| CKD benchmark | `phase22_ckd_extra_trees_leaf3.joblib` | `a05e4a646262e61a8c10aa28ca03d9ac6b86f44ceb2966fe5a1614351b67d7f5` | .970 / 1.000 / 1.000 (n=100) | CPU |
| UCI 529 symptom survey | `phase22_diabetes_529_extra_trees_leaf3.joblib` | `53cf4f1582f9e21161267f0aa0d661d51bd324497af04135427f10939c26d87b` | .829 / .958 / .980 (n=105) | CPU |
| PTB-XL ECG abnormal-record classification | `phase22_ecg.pt` | `fc6badf8e5720e83c84fe9f4c440e90f87b8e70ede4be4274e375a1a416bb9ef` | .708 / .781 / .783 (n=48) | RTX 4050 |
| ILPD benchmark | `phase22_liver_extra_trees_leaf3.joblib` | `a98361b63a409eb85efa7c9be42ec5db66d99c2c2cf67360f054d8b362b7fcbe` | .762 / .781 / .898 (n=143) | CPU |
| Pediatric PneumoniaMNIST | `phase22_cxr.pt` | `6621f59fcb3c8719ad990bf1d3652e26cb203a78e6897a65f76da658ed82690d` | .835 / .915 / .904 (n=449) | RTX 4050 |

These are narrow retrospective benchmark metrics. Patient-level independence, clinical applicability, and external
validation remain unresolved; none of the values is a clinical performance claim. Full methodology and limitations
are in [Phase 22 evaluation](PHASE22_SEVEN_DISEASE_TRAINING.md) and [Phase 23 replay](PHASE23_MODEL_VALIDATION.md).
