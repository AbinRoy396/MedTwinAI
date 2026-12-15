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

## US source check on 15 December 2026

DailyMed version histories were checked for the following US SPL records. These are publication dates, distinct from internal revision dates. The links resolve to living labels. Recheck versions before updating. Product identity and selected passages were checked. Comprehensive contraindication, interaction, monitoring and adverse-effect coverage remains unverified for **every** row. Generic-only records do not imply a brand match. The tests freeze the declared set IDs, versions, aliases, oral forms and strengths and reject mismatches.

| Source and ingredient | Version | Published | Oral form | Strengths in mg | Selected sections for review |
|---|---:|---|---|---|---|
| [metformin](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ed6e6f87-ddd7-4c9d-a263-47154d3a9478) | 103 | 2026-12-03 | immediate-release tablet | 500, 850, 1000 | 2.4, 4, 6.1, 7 |
| [lisinopril](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=838c2d78-d2d8-4981-9ec9-e50ef9e1a5d8) | 2 | 2025-05-05 | tablet | 2.5, 5, 10, 20, 30, 40 | 5.2, 5.3, 6.1, 7.4 |
| [losartan](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9949448f-c3b9-44ee-94ed-c1aca8c90f39) | 9 | 2026-01-21 | film-coated tablet | 25, 50, 100 | 4, 5.3, 6.1, 7.4 |
| [amlodipine](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=abd6a2ca-40c2-485c-bc53-db1c652505ed) | 29 | 2025-06-09 | tablet | 2.5, 5, 10 | 5.1, 5.3, 6.1, 7.2 |
| [atorvastatin](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=a60cc18b-0631-4cf0-b021-9f52224ece65) | 8 | 2026-07-15 | film-coated tablet | 10, 20, 40, 80 | 2.5, 5.1, 5.3, 6.1 |
| [spironolactone](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=0fed2822-3a03-4b64-9857-c682fcd462bc) | 26 | 2026-11-23 | film-coated tablet | 25, 50, 100 | 4, 5.1, 6, 7.1 |
| [empagliflozin](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=faf3dd6a-9cd0-39c2-0d2e-232cb3f67565) | 32 | 2026-11-13 | film-coated tablet | 10, 25 | 5.2, 6.1, 12.1 |
| [dapagliflozin](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=72ad22ae-efe6-4cd6-a302-98aaee423d69) | 49 | 2026-09-11 | film-coated tablet | 5, 10 | 5.2, 6.1, 12.1 |
| [furosemide](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=2c9b4d8f-0770-482d-a9e6-9c616a440b1a) | 7 | 2025-10-02 | tablet | 20, 40, 80 | Warnings, Precautions, Adverse Reactions |
| [glimepiride](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=657f1b51-2f82-44f6-a23d-97f4b34b3c45) | 22 | 2026-11-09 | tablet | 1, 2, 4 | 4, 5.1, 6.1, 7 |

The legacy JSON effect field uses a 6.1 suffix. For spironolactone and furosemide follow the explicit source sections above. Partner-only names such as clarithromycin have no standalone product assessment. Class overlap uses both SGLT2 labels and preserves the unknown interaction warning. See [KDIGO 2024](https://kdigo.org/wp-content/uploads/2024/03/KDIGO-2024-CKD-Guideline.pdf#page=40) practice points 2.1.3 and 2.1.5 for recorded CKD trend review. The 90-day freshness window is a synthetic software convention.
