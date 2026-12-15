# MedTwinAI v1.1 — independent clinical review package

**Review status: pending.** No clinical endorsement or validation is asserted.

## Intended use
Educational, synthetic-data, clinician-supervised medication safety review. No autonomous prescriptions, medication selection, or patient-specific dose adjustments.

## Products to review
Existing catalog: metformin, lisinopril, losartan. Expanded candidates: amlodipine, atorvastatin, spironolactone, empagliflozin, dapagliflozin, furosemide, glimepiride.

Each is represented by a selected **US DailyMed** label summary. Indian jurisdiction applicability is not established.

## Rule-by-rule reviewer worksheet

For **each** product and alert rule, record:

| Field | Reviewer entry |
| --- | --- |
| Ingredient, brand, formulation, route, strength | Pending |
| DailyMed set ID, label revision, publication date | Pending |
| Exact source section and claim | Pending |
| Contraindication / interaction / adverse effect classification | Pending |
| Applicable patient factors and missing information | Pending |
| Appropriate urgency and clinician review action | Pending |
| Local jurisdiction / licensing applicability | Pending |
| Reviewer qualification, name, date | Pending |
| Accepted / revise / reject, with reason | Pending |

## Safety questions for qualified review
1. Are interactions and contraindications accurately distinguished?
2. Are therapeutic duplication alerts appropriately limited to verified classes?
3. Do renal, hepatic, and cardiovascular alerts use correctly interpreted observations and units?
4. Are adverse-effect timelines described as associations rather than causation?
5. Are label revisions and section numbers current and correctly attributed?
6. Are uncertain and unsupported combinations explicitly marked as unassessed?
7. Do patient-facing reports contain only clinician-approved findings?

## Sign-off

**Qualified clinician/pharmacist:** Not assigned.

**Date:** Pending.

**Decision:** Pending.

**Limitations:** Software tests and project-authored synthetic scenarios cannot substitute for independent clinical adjudication or regulatory review.

## Case review

Use the [product register](V11_MEDICATION_COVERAGE.md) and the [29 expected case outputs](../scripts/evaluate_renal_review.py). Reproduce the [input records](../backend/app/safety_fixtures.py) before comparing findings.

| Case | Expected review |
|---|---|
| declining | Renal review, missing UACR, possible symptom association, no causal conclusion |
| potassium_pair | Interaction review against section 7.1 |
| class_overlap | Possible therapeutic duplication and unknown pair evidence |
| allergy and anuria | Ingredient allergy and condition contraindication respectively |
| unknown_start and postcourse | Uncertain exposure and an alternative symptom explanation respectively |
| liver_change and stenosis | Hepatic and cardiovascular context respectively |
| albuminuria | Verify CKD history and repeat UACR context |

Record disagreements, false reassurance, excessive alerts, suggested evidence changes and a retest decision per case. This future review is separate from academic software acceptance.
