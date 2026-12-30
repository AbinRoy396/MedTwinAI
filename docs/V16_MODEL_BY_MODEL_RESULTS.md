# v1.6 model-by-model results

The source of truth is [`../ai/evaluation/v16_all_model_results.csv`](../ai/evaluation/v16_all_model_results.csv) and its structured JSON sibling. The inventory intentionally contains blank metrics for models without a fresh independent test replay. Blank/`N/A` values are not zero.

| Group | Count | Status | Evidence |
|---|---:|---|---|
| Release artifacts in `release_manifest.json` | 19 | 5 PASS, 14 BLOCKED | Five public disease artifacts replayed; remaining release artifacts lack held-out replay evidence |
| Phase 22 offline research | 5 | PASS | Fresh original artifact/dataset replay, metrics reproduced |
| Phase 25 offline research | 2 | PASS | Fresh saved artifact prediction replay matched; metrics recalculated |
| v1.5 research models | 2 | PASS | `scripts.v15_verify.py` fresh parameter reconstruction and saved test replay |
| **Total** | **28** | **14 PASS / 14 BLOCKED** | Coverage 50.00% |

Every release artifact was individually inventoried with its SHA-256. The previous `fusion_model_gbdt.joblib` and `tabular_model_hgb.joblib` deserialization errors were caused by the Python 3.10/NumPy 1.26 environment. Both loaded in the recovered Python 3.12 environment; artifact bytes and hashes were unchanged. The CheXpert checkpoint required its actual direct DenseNet121 architecture (with a seven-output classifier) for strict state loading, rather than the differently wrapped application class. It now strictly loads. No release artifact is labeled PASS on load evidence alone.

Specific metric rows for all independently replayed models, plus per-model hash, loading status, missing-data reason, and test sample count, are in the CSV and JSON exports. The seven release disease families requested (stroke, sepsis, heart, diabetes, CKD, liver, pneumonia) are all represented; release-task metrics are `NOT VERIFIED` because the release artifacts themselves were not independently replayed.
