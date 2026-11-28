# Medication Rule Evaluation

Evaluated 8 labeled synthetic software-conformance scenarios against the local, versioned catalog. Labels describe expected implementation behavior, not clinical ground truth.

| Category | Cases | Expected positive cases | Missed alerts | Incorrect alerts | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| drug_interaction | 8 | 1 | 0 | 0 | 1.000 | 1.000 |
| allergy_match | 8 | 1 | 0 | 0 | 1.000 | 1.000 |
| contraindication | 8 | 1 | 0 | 0 | 1.000 | 1.000 |
| missing_allergy_status | 8 | 1 | 0 | 0 | 1.000 | 1.000 |
| unsupported_drug | 8 | 1 | 0 | 0 | 1.000 | 1.000 |

## Scenario detail

| Scenario | Expected labels | Observed labels | Catalog coverage | Allergy status |
| --- | --- | --- | --- | --- |
| known-interaction | drug_interaction | drug_interaction | covered | none_known |
| catalog-alias-allergy | allergy_match | allergy_match | covered | known |
| renal-contraindication | contraindication | contraindication | covered | none_known |
| allergy-class-not-inferred | none | none | covered | known |
| unknown-allergy-status | missing_allergy_status | missing_allergy_status | covered | unknown |
| explicit-none-known | none | none | covered | none_known |
| unsupported-drug | unsupported_drug | unsupported_drug | unsupported | none_known |
| stopped-interacting-medication | none | none | covered | none_known |

The set exercises interaction, allergy alias, contraindication, unknown and explicitly none-known allergy status, inactive medication, and unsupported-drug paths. Exact-name/catalog alias matching does not test class cross-reactivity. These counts do not estimate clinical sensitivity or safety. Regenerate with `python scripts/evaluate_medication_rules_and_simulation.py` from the repository root.
