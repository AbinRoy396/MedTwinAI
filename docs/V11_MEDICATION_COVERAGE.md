# MedTwinAI v1.1 — medication coverage register

**Scope:** Source-code inventory, not an independently verified medication reference.

The catalog currently declares **10 selected products**:

| Ingredient key | Representative brand | Review status |
| --- | --- | --- |
| metformin | Metformin hydrochloride | Independent review pending |
| lisinopril | Zestril | Independent review pending |
| losartan | Cozaar | Independent review pending |
| amlodipine | Norvasc | Independent review pending |
| atorvastatin | Lipitor | Independent review pending |
| spironolactone | Aldactone | Independent review pending |
| empagliflozin | Jardiance | Independent review pending |
| dapagliflozin | Farxiga | Independent review pending |
| furosemide | Lasix | Independent review pending |
| glimepiride | Generic reference | Independent review pending |

Sources, set IDs, selected versions, label dates and sections are defined in `backend/app/medication_reference.py` and `backend/app/medication_expansion.py`. Each must be checked against its actual source before any claim of evidence verification.

## Coverage boundaries

- The interaction engine implements **selected, explicit pairs**, not a comprehensive interaction database.
- Some interaction partners are represented for pair detection but **not** as fully supported medication products.
- Formulation, route, and strength mismatches remain coverage gaps.
- Unassessed combinations are **unknown**, not safe.
- Source jurisdiction is **US**; Indian prescribing applicability and licensing require separate review.
- Label-derived facts are not independent clinician validation.

## Next evidence acceptance steps

1. Confirm the actual label content, set ID, revision and effective date for each product.
2. Trace each alert to a source section and verify clinical wording.
3. Record changes between label versions and invalidate stale rule assumptions.
4. Obtain qualified clinical/pharmacist review before asserting clinical reliability.
