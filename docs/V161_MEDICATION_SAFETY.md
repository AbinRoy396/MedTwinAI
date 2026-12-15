# v1.6.1 medication safety evaluation

Three learned medication classifiers are **BLOCKED** for predictive validation. Their source generator `ai/medication/medication_ml.py` creates seeded synthetic features and labels. Historical artifact metrics therefore do not measure independent medication outcomes. No independent human-labeled/reference-standard cases are available locally.

Separately, the existing deterministic medication rules were replayed against 13 versioned synthetic software-conformance scenarios. These hand-authored expectations are not independently adjudicated clinical labels and do not represent the learned ADR/DDI/outcome classifiers.

| Rule category | Cases | TP | FP | FN | Precision | Recall |
|---|---:|---:|---:|---:|---:|---:|
| drug_interaction | 13 | 2 | 0 | 0 | 1.0 | 1.0 |
| allergy_match | 13 | 3 | 0 | 0 | 1.0 | 1.0 |
| contraindication | 13 | 1 | 0 | 0 | 1.0 | 1.0 |
| missing_allergy_status | 13 | 2 | 0 | 0 | 1.0 | 1.0 |
| unsupported_drug | 13 | 2 | 0 | 0 | 1.0 | 1.0 |
| partial_coverage | 13 | 4 | 0 | 0 | 1.0 | 1.0 |

The 13 cases cover programmed pair interactions, recorded allergy matches, contraindication rules, unknown allergy status, unsupported drugs and partial catalog coverage. This is conformance only. Serious-interaction sensitivity, contraindication miss rate on a representative clinical cohort, model accuracy/F1, external false negatives, and predictive abstention/coverage remain **NOT VERIFIED**. Evaluation coverage for these learned models is 0%. Resolving the block requires governed independently adjudicated medication cases with patient/group split identity, source documentation, and feature mapping. Exact cases and output are in `ai/evaluation/v161_medication_twin_synthetic.json`; scenario SHA-256 is `07e57a07866129f4773922b931987f72d7cc3f67fa25dcc2d1b61df591584c53`.
