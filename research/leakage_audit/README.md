# Leakage audit

Full CKD AUROC 1.000, restricted lab-exclusion AUROC .930, minimal age and blood pressure .750, missingness-only .856. Some restricted symptoms and comorbidities could be assessed during diagnostic workup. The analysis does not establish an index time.

The exploratory heart protocol removes exact within-site duplicates and matches to Cleveland, retaining 292, 120 and 199 rows. Fixed-artifact historical replay uses different exclusion rules and retains 293, 123 and 200. Comparisons across these analyses must account for the different rows.

The image replay found no exact training match and flagged 172 test images at difference-hash distance at most two. Hash candidates are unadjudicated. Validation-partition similarity, patient identities, and modality-specific near duplicates remain unresolved.

Liver had 13 exact duplicates removed before splitting. No exact conflicting feature groups remained in the reported tabular data. Tabular near-duplicate adjudication and prediction-time feature ordering were not independently established. Synthetic masking never substitutes for natural missingness validation.
