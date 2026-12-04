# Phase 23 model-improvement review

## Decision

No additional training or threshold tuning was performed. Phase 23's goal was to verify Phase 22 state. The independent replays matched all five saved experiment reports, so changing a model would make this verification non-comparable and would not resolve the data-independence blockers.

| Category | Prior comparison and Phase 22 measured result | Phase 23 conclusion |
|---|---|---|
| CKD | Phase 22 selected ExtraTrees: .970 accuracy / 1.000 AUROC / 1.000 AUPRC; 3 false negatives / 100 test rows. A missingness-only validation baseline was also strong. | Do not treat the near-perfect score as improvement evidence. No patient IDs, index-time provenance or independent cohort. |
| Diabetes | UCI 529 grouped-profile ExtraTrees: .829 / .958 / .980 at validation-selected threshold .15; sensitivity .955, specificity .605. | Threshold changes trade specificity for sensitivity; test results were only replayed, not retuned. Survey labels are not incident diabetes prediction. |
| Heart | PTB-XL binary ECG: .708 / .781 / .783; sensitivity .583 on 48 tests. | Narrow label; small test size and class errors preclude broad cardiac claims. |
| Liver | ILPD ExtraTrees: .762 / .781 / .898; sensitivity .804, specificity .659, 20/102 positive cases missed. | Do not optimize accuracy alone; external and patient-level validation absent. |
| Lung | PneumoniaMNIST: .835 / .915 / .904; sensitivity .966 and specificity .645 on 449 filtered pediatric images. | Threshold and pediatric cohort limit transfer. Hash-based deduplication is not identity linkage. |
| Sepsis / stroke | No real-cohort metrics. | No numeric comparison or claimed improvement is possible. |

No external validation, fairness/subgroup analysis, prospective evaluation, or calibration recalibration was attempted. Any next model iteration requires patient-level identity where possible, feature timing relative to outcome, a locked test set, cohort-specific metrics, and review of false negatives before a threshold change. Research performance must not be used to activate inference.
