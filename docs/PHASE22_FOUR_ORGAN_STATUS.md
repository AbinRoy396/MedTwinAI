# Phase 22 four-organ imaging status

| Area | Phase 22 status | Experiment / data | Measured results or blocker |
|---|---|---|---|
| Lungs | **Trained and evaluated** | Pediatric 28×28 grayscale PneumoniaMNIST, official partitions, image-hash screen, compact CNN, RTX 4050, eight epochs, seed 1907 | Filtered held-out n=449: accuracy .8352, AUROC .9146, AUPRC .9040, sensitivity .9662, specificity .6448, TN/FP/FN/TP 118/65/9/257. Excluded 131 validation and 175 test images; this does not establish patient independence or adult performance. |
| Heart | **ECG trained and evaluated; other imaging modalities not attempted** | PTB-XL 1.0.3 bounded patient-grouped subset; 12 leads × 1,000 samples; compact 1D CNN; RTX 4050, eight epochs, seed 1907 | Held-out n=48: accuracy .7083, AUROC .7813, AUPRC .7831, sensitivity .5833, specificity .8333, TN/FP/FN/TP 20/4/10/14. ECG classification is not all-heart-disease diagnosis. Echo, CT and MRI were not trained. |
| Kidneys | **Blocked / not trained** | No real CT or ultrasound dataset acquired | KiTS23 access/size was not verified against the automatic-download limit; no patient-split segmentation experiment. No Dice/IoU. Tumor segmentation would not predict CKD. |
| Liver | **Blocked / not trained** | No real CT or MRI segmentation dataset acquired | LiTS/MSD access, archive size and overlap concerns remain. No Dice/IoU. The tabular ILPD experiment is a different task and is not a liver imaging model. |

All imaging checkpoints remain outside Git in `D:\MedTwinAI-phase22\artifacts`. The ECG and CXR state dictionaries passed strict load checks and finite synthetic-shape smoke tests. No image/report discrepancy claim, clinical inference route or imaging registry entry was added.
