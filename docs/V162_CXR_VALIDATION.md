# v1.6.2 Chest X-ray Validation

Status: **FAIL** by predictive performance on the external benchmark. Exact artifact SHA-256 `55e4e4bb6c8a63e30301f2a6fe175e97ce37cca0d813f8cf2a231f6c0ebcf1ef`. Checkpoint metadata identifies it as `1.0-chexpert-dev-stub` and states it is a development stub. The seven-output DenseNet checkpoint now strictly loads through the application wrapper after a namespace-only compatibility map.

## Independent benchmark

Dataset: [CheXpert](https://stanfordmlgroup.github.io/competitions/chexpert/) official radiologist-labeled validation subset. Evaluated 234 images from 200 patients; the local training CSV and validation IDs shared 0 patient IDs. Threshold: 0.5. Dataset manifest SHA-256: `f56893bde2141ef2958a8a676179268738a41c69bbb189135c645e7ae882d20b`; validation CSV SHA-256: `7739f6850dc581938aebe13ccc1931e6d980cf7e981cbcd255068b3aac3ef442`. Images remain in ignored local storage and are not committed.

Macro metrics: AUROC 0.476; accuracy 0.572; sensitivity 0.429; specificity 0.571; F1 0.146.

| Finding | N+ | Sensitivity | Specificity | Precision | F1 | AUROC | PR-AUC | Brier | 95% patient CI (AUROC) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Atelectasis | 80 | 1.000 | 0.000 | 0.342 | 0.510 | 0.402 | 0.278 | 0.356 | [0.32307921630280506, 0.4822880702170817] |
| Cardiomegaly | 68 | 0.000 | 1.000 | 0.000 | 0.000 | 0.594 | 0.373 | 0.239 | [0.5015464426877471, 0.6735902838672363] |
| Consolidation | 33 | 0.000 | 1.000 | 0.000 | 0.000 | 0.608 | 0.228 | 0.221 | [0.49628663669179657, 0.7148952440391652] |
| Edema | 45 | 0.000 | 1.000 | 0.000 | 0.000 | 0.619 | 0.259 | 0.225 | [0.5210373350732201, 0.7036119316790831] |
| Pleural Effusion | 67 | 1.000 | 0.000 | 0.286 | 0.445 | 0.346 | 0.220 | 0.262 | [0.2692386896117567, 0.43081779586834734] |
| Pneumonia | 8 | 1.000 | 0.000 | 0.034 | 0.066 | 0.492 | 0.039 | 0.370 | [0.3177229186898561, 0.6776690967470259] |
| Pneumothorax | 8 | 0.000 | 1.000 | 0.000 | 0.000 | 0.271 | 0.025 | 0.215 | [0.16273382403897108, 0.40812661005629236] |

The held-out subset is small, includes rare labels, and comes from one source. Results are technical external benchmark evidence only; this does not establish diagnostic performance or clinical readiness.
