# Medication Rule Evaluation

Evaluated 13 labeled synthetic software-conformance scenarios against the local, versioned catalog. Most scenarios check implementation behavior. Product-label scenarios use a public reference to identify coverage gaps. These synthetic scenarios have no independent reviewer.

| Category | Cases | Expected positive cases | Missed alerts | Incorrect alerts | Precision | Recall |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| drug_interaction | 13 | 2 | 0 | 0 | 1.000 | 1.000 |
| allergy_match | 13 | 3 | 0 | 0 | 1.000 | 1.000 |
| contraindication | 13 | 1 | 0 | 0 | 1.000 | 1.000 |
| missing_allergy_status | 13 | 2 | 0 | 0 | 1.000 | 1.000 |
| unsupported_drug | 13 | 2 | 0 | 0 | 1.000 | 1.000 |
| partial_coverage | 13 | 4 | 0 | 0 | 1.000 | 1.000 |

## Scenario detail

| Scenario | Expected labels | Observed labels | Catalog coverage | Allergy status | Reference |
| --- | --- | --- | --- | --- | --- |
| known-interaction | drug_interaction | drug_interaction | covered | none_known | — |
| catalog-alias-allergy | allergy_match | allergy_match | covered | known | — |
| renal-contraindication | contraindication | contraindication | covered | none_known | — |
| allergy-class-not-inferred | none | none | covered | known | — |
| unknown-allergy-status | missing_allergy_status | missing_allergy_status | covered | unknown | — |
| explicit-none-known | none | none | covered | none_known | — |
| unsupported-drug | unsupported_drug | unsupported_drug | unsupported | none_known | — |
| combination-ingredient-allergy | allergy_match, partial_coverage | allergy_match, partial_coverage | partial | known | [Product label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=04a31a42-d79e-bbb4-e063-6394a90a63ee) |
| combination-anticoagulant-interaction | drug_interaction, partial_coverage | drug_interaction, partial_coverage | partial | none_known | [Product label](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=04a31a42-d79e-bbb4-e063-6394a90a63ee) |
| mapped-combination-without-context | missing_allergy_status, partial_coverage | missing_allergy_status, partial_coverage | partial | unknown | — |
| combination-unrelated-allergy | partial_coverage | partial_coverage | partial | known | — |
| unsupported-drug-exact-recorded-allergy | allergy_match, unsupported_drug | allergy_match, unsupported_drug | unsupported | known | — |
| stopped-interacting-medication | none | none | covered | none_known | — |

The set exercises interaction, allergy alias, contraindication, unknown and explicitly none-known allergy status, inactive medication, and unsupported-drug paths. Exact-name/catalog alias matching does not test class cross-reactivity. These counts do not estimate clinical sensitivity or safety. Regenerate with `python scripts/evaluate_medication_rules_and_simulation.py` from the repository root.
