# Phase 23 four-organ imaging status

| Area | Phase 23 status | Evidence and limitations |
|---|---|---|
| Lungs | **Trained and evaluated previously; independently verified in Phase 23** | Pediatric 28×28 PneumoniaMNIST model, RTX 4050 CUDA training, held-out n=449: accuracy .835, AUROC .915, AUPRC .904. Phase 23 strict-loaded the checkpoint and replayed the test results on CPU. Patient independence is unverified; this is not adult/general lung validation. |
| Heart | **Trained and evaluated previously; independently verified in Phase 23** | Compact binary PTB-XL ECG model, RTX 4050 CUDA training, patient-grouped subset, held-out n=48: accuracy .708, AUROC .781, AUPRC .783. Strict load and CPU replay passed. This is not echocardiography, cardiac CT/MRI, or diagnosis of every heart disease. |
| Kidneys | **Blocked** | No authorized kidney CT/ultrasound acquisition, segmentation model, Dice/IoU, or patient-level split. KiTS23 task/license were reviewed; size was not verified. |
| Liver | **Blocked** | No authorized liver CT/MRI acquisition, segmentation model, Dice/IoU, or patient-level split. MSD Task03 is a candidate but archive size/overlap were not verified. |

No image experiment was run in Phase 23. The two verified image models and their run records remain external offline research artifacts. No discrepancy detector or production image inference was added.
