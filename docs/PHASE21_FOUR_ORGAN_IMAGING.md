# Phase 21 four-organ imaging and signal experiments

All experiment data and checkpoints are stored outside Git. The trained networks are compact, initialized from scratch, and evaluated offline. No clinical gate, model registry entry, or inference route was changed.

| Area | Status | Task and data | Measured result |
|---|---|---|---|
| Lung | **Trained and evaluated** | Pediatric 28×28 PneumoniaMNIST binary CXR classification; official train/validation/test partitions; difference-hash screen against prior partitions; RTX 4050, PyTorch 2.12.0+cu132, seed 1907, eight epochs. | Held-out n=449: accuracy .8352, AUROC .9139, AUPRC .9034, sensitivity .9662, specificity .6448, F1 .8741, Brier .1313; TN/FP/FN/TP 118/65/9/257. Peak allocated VRAM 22,146,560 bytes; fit/evaluation 3.745 s; wall 6.530 s. |
| Heart | **ECG trained and evaluated; imaging modalities not attempted** | PTB-XL 1.0.3 bounded, balanced, patient-grouped subset; 12 leads, 100 Hz, 1,000 samples/lead; binary abnormal-record task; RTX 4050, seed 1907, eight epochs. | Held-out n=48: accuracy .6875, AUROC .7830, AUPRC .7836, sensitivity .5833, specificity .7917, F1 .6512, Brier .2267; TN/FP/FN/TP 19/5/10/14. Peak allocated VRAM 22,775,296 bytes; fit/evaluation .633 s; wall 2.883 s. This does not diagnose every heart disease. |
| Kidney | **Blocked / not trained** | No KiTS23 CT or authorized ultrasound cohort acquired. Phase 19 preprocessing checks used synthetic arrays only. | No real cohort Dice/IoU or CKD result. KiTS23 size/access suitability was not verified under the 2 GB automatic acquisition limit; tumor segmentation would not predict CKD. |
| Liver | **Blocked / not trained** | No LiTS/MSD CT cohort acquired. Phase 19 preprocessing checks used synthetic arrays only. | No real cohort Dice/IoU or liver-disease result. MSD/LiTS acquisition exceeds or has unresolved access/overlap constraints; segmentation would not classify all liver diseases. |

## Dataset and preprocessing facts

- CXR input is grayscale uint8 28×28, converted to float32 and divided by 255, shape `(1, 28, 28)`. The release test had 624 images before the existing similarity screen; 175 were excluded, leaving 449. Validation excluded 131 of 524. This image hash heuristic cannot establish patient independence. No patient IDs are present.
- ECG input is finite float32 with shape `(12, 1000)`. PTB-XL official folds and unique patient IDs were retained in the 216-person balanced subset (128 train, 40 validation, 48 test). The underlying task remains a small binary ECG classification benchmark, not an all-heart-disease diagnosis.
- Checkpoint selection used validation AUROC; final test data were not used for model selection. Peak GPU allocations were far below the available 6 GB VRAM. ECG and CXR GPU jobs were run sequentially.

## Repeatability and interpretation

Repeated seeded GPU runs used the same data partitions but did not produce identical weights. ECG accuracy, AUROC, AUPRC and confusion counts matched, with a small Brier-score change from .22667 to .22668. The repeated CXR run returned accuracy .8330, AUROC .9134 and AUPRC .9028 versus .8352, .9139 and .9034 on the first run. A strict PyTorch deterministic-algorithm attempt failed because `adaptive_avg_pool2d_backward_cuda` has no deterministic implementation in this installed runtime. The limitation is recorded in the [GPU report](PHASE21_GPU_ENVIRONMENT.md); no deterministic result is claimed.

Repeat checkpoints are at `D:\MedTwinAI-phase21\checkpoints\repeat`. The first-run and repeat JSON logs are in `D:\MedTwinAI-phase21\metrics`. Neither run is suitable for clinical use or integration.
