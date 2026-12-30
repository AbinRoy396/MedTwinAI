# V3.2 data quality audit

Task | Rows | Positive | Groups | Repeated profiles | Conflicting profiles | Missing cells
--- | --- | --- | --- | --- | --- | ---
ckd | 229 | 145 | 229 | 0 | 0 | 626
diabetes | 576 | 201 | 576 | 0 | 0 | 475
heart | 303 | 139 | 303 | 0 | 0 | 6
liver | 323 | 228 | 323 | 0 | 0 | 3
stroke | 3283 | 119 | 3283 | 137 | 13 | 34

See each task JSON under ai/evaluation/v32 for field counts. Repeated profiles cannot prove patient identity. CKD missingness alone reached .856 AUROC versus .714 with age and BP. Verify collection timing before using diagnostic workup variables. Diabetes AUROC fell from .839 to .765 without glucose and .745 without glucose and insulin. Removing insulin alone yielded .840. Check lab units and invalid zero coding before transfer. No new survey cycle L fitting.
