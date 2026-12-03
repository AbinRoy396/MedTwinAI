# Public Disease Operating-Point Audit

Thresholds were selected on training-only five-fold out-of-fold predictions. Each holdout uses the original benchmark's stratified split. The targets are exploratory and this audit reuses previously examined holdouts. Independent evaluation remains outstanding.

| Model | Policy or feature set | Threshold | ROC-AUC | Recall | Specificity | Missed positives | False positives |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Diabetes | Existing feature set | 0.290 | 0.824 | 0.776 | 0.688 | 15 | 39 |
| Diabetes | Training recall ≥80% | 0.284 | 0.824 | 0.776 | 0.680 | 15 | 40 |
| Liver | Existing feature set | 0.745 | 0.752 | 0.578 | 0.902 | 43 | 4 |
| Liver | Training specificity ≥75% | 0.694 | 0.752 | 0.647 | 0.732 | 36 | 11 |
| Kidney | Existing feature set | 0.470 | 1.000 | 0.984 | 1.000 | 1 | 0 |
| Kidney | Age and blood pressure | 0.700 | 0.750 | 0.468 | 0.921 | 33 | 3 |
| Kidney | Missingness indicators only | 0.470 | 0.823 | 0.742 | 0.868 | 16 | 5 |

The kidney comparisons show how much separation remains with minimal inputs or with missingness alone. The comparisons cannot establish whether measurements preceded diagnosis. The candidate thresholds are research comparisons; the application still uses its existing artifacts.

- Diabetes (192 evaluation rows), SHA-256 `4eddd5b2b64679e8888348e306520a393d6a28e1ddc9643cfb76fc5d912d6d40`.
- Liver (143 evaluation rows), SHA-256 `dbb065e6bf2b226b6d9c04f066ddc0b45173861dfb3a4df83f3710d3927ef5de`.
- Kidney (100 evaluation rows), SHA-256 `0eeea8d17f5ad8792d854999d6ddf1602ec4e116616f6ccdfdaef0ba8109e694`.

Run `python -m ai.audit_public_operating_points` from the repository root.
