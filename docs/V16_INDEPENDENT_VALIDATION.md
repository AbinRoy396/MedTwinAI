# v1.6 independent validation summary

This audit separates artifact integrity/loading from held-out predictive validation. SHA-256 agreement and successful deserialization are not predictive validation.

## Independently replayed models

| Model | Test n | Accuracy | Sensitivity | Precision | F1 | ROC-AUC | PR-AUC | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Release public CKD | 100 | 99.00% | 98.39% | 100.00% | 99.19% | 1.0000 | 1.0000 | PASS replay |
| Release public diabetes | 192 | 71.88% | 77.61% | 57.14% | 65.82% | 0.8239 | 0.6960 | PASS replay |
| Release UCI heart benchmark (Hungarian site) | 293 | 80.20% | 76.19% | 70.80% | 73.39% | 0.8347 | 0.7118 | PASS replay; two additional sites below |
| Release public liver | 143 | 67.13% | 57.84% | 93.65% | 71.52% | 0.7520 | 0.9069 | PASS replay |
| Release public PneumoniaMNIST | 624 | 87.34% | 97.44% | 84.63% | 90.58% | 0.9241 | 0.9228 | PASS replay; low-resolution/domain limits |
| v1.5 historical stroke status | 1,109 | 62.40% | 78.26% | 8.13% | 14.72% | 0.7513 | 0.0983 | PASS computationally; poor precision/alert burden |
| v1.5 sepsis next-12-hour proxy | 1,313 | 81.65% | 42.86% | 1.25% | 2.43% | 0.7193 | 0.0141 | PASS computationally; only 7 events |
| Phase 22 CKD | 100 | 97.00% | 95.16% | 100.00% | 97.52% | 1.0000 | 1.0000 | PASS replay |
| Phase 22 diabetes survey | 105 | 82.86% | 95.52% | 81.01% | 87.67% | 0.9580 | 0.9800 | PASS replay |
| Phase 22 liver | 143 | 76.22% | 80.39% | 85.42% | 82.83% | 0.7807 | 0.8976 | PASS replay |
| Phase 22 ECG | 48 | 70.83% | 58.33% | 77.78% | 66.67% | 0.7813 | 0.7831 | PASS replay; small cohort |
| Phase 22 PneumoniaMNIST | 449 | 83.52% | 96.62% | 79.81% | 87.41% | 0.9146 | 0.9040 | PASS replay; low resolution/domain limits |
| Phase 25 historical stroke status | 785 | 84.84% | 36.00% | 8.04% | 13.14% | 0.8157 | 0.1040 | PASS computationally; weak positive detection |
| Phase 25 sepsis hourly label | 12,615 hours | 84.83% | 36.43% | 2.72% | 5.06% | 0.6379 | 0.0458 | PASS computationally; only 15 test patients |

These are retrospective benchmark results, not clinical validity. Dataset/split provenance and replay evidence are recorded in the JSON evidence files under `ai/evaluation/`. For Phase 22, the five original checkpoint artifacts, source checksums, feature order, strict state loading, and independent held-out inference were rerun. For Phase 25, the two original external artifacts were freshly loaded and their held-out score vectors matched the saved replay arrays exactly before metrics were recalculated from held-out labels.

## Coverage

Heart benchmark additional held-out sites: Switzerland (n=123, accuracy 80.49%, sensitivity 82.61%, specificity 50.00%, ROC-AUC 0.7641) and VA (n=200, accuracy 73.00%, sensitivity 83.89%, specificity 41.18%, ROC-AUC 0.6844). Results are deliberately shown site by site because pooled metrics would obscure site differences.

Inventory denominator: 28 persisted model instances (19 release artifacts, seven offline Phase 22/25 checkpoints, two v1.5 research models). Status: **14 PASS, 0 confirmed predictive FAIL, 14 BLOCKED; coverage 50.00% (14/28)**. The Phase 25 metrics and v1.5 model rows share underlying tasks but are separate saved models, so each is counted. PASS means a fresh replay reproduced held-out inference and metrics, not that performance is adequate or safe.

All 19 release artifact files matched their release-manifest hashes. All 17 joblib artifacts deserialized in Python 3.12 / NumPy 2.5.4 / scikit-learn 1.7.2 / joblib 1.6.0. Both PyTorch artifacts loaded with strict state-dict compatibility using their actual architectures. Five release public-data artifacts have fresh independent replay results. The other 14 release artifacts remain BLOCKED; the successful Phase 22 research checkpoints are distinct artifacts and do not validate release ECG/CXR models.

## Limits and unresolved areas

- Release tabular, fusion, medication, sepsis, stroke demo and imaging models have no independent held-out replay evidence in this audit.
- The v1.6 stroke candidate increases raw accuracy but loses sensitivity and worsens calibration; it is not adopted.
- The v1.5 sepsis set contains only seven positives; Phase 25 sepsis held-out data has 15 patients. Event-level sensitivity, warning lead-time calibration, and hospital generalization remain uncertain.
- ECG Phase 22 has only 48 held-out signals; patient-level grouping is documented in source work, but external site evaluation is absent.
- PneumoniaMNIST is 28x28 pediatric imaging and cannot establish performance on adult or full-resolution clinical imaging. Some near-duplicate images remain as reported by the prior image audit.
- Phase 25 stroke is self-reported historical status; it is not future risk prediction. Only 25 test positives.
- Medication serious-interaction and contraindication false negatives were not measured on independent labels.
- No predictive evaluation of Digital Twin forecasts was produced in this audit.
- Model PASS does not establish clinical validity or deployment safety.
