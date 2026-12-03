# Phase 4B read-only medication safety integration

[Reconciled safety evaluator](../backend/app/reconciled_medication_safety.py) is an explicitly invoked internal service. It consumes a Phase 4A reconciliation snapshot and optional trusted clinical facts bound to the same patient and snapshot ID. [The PostgreSQL evidence reader](../backend/app/medication_evidence.py) reuses the existing clinician session, assignment, scope and revocation checks before evaluating. It loads no private document bytes or extraction text. No live route, background job or chart writer calls this service.

## Exposure eligibility

Every evidence record receives a disposition with its stable evidence ID, category, chart status and limitations. Only current clinician-verified courses with durable course IDs, consistently resolved single-ingredient catalog identities and documented strength, dose, route and frequency can enter a rule check. Medication names use the existing exact identifier and alias lookup. The adapter checks regimen documentation without interpreting quantities, converting units or validating a prescribed dose. Combination products are outside this exposure contract.

Prescriptions, patient-reported use, dispensing and document evidence remain distinct. This applies even when a clinician verified the extraction. Discontinued, completed, historical and superseded rows do not participate. Parallel or conflicting evidence withheld by reconciliation stays out of definitive checks. An exact replay of the same evidence cannot create duplicate findings. Corrections are reflected through a rebuilt snapshot, with the prior evidence still auditable.

## Reused rules and clinical context

| Check | Required inputs and behavior |
| --- | --- |
| Known drug interaction | Two eligible current ingredients. Uses the existing interaction rule lookup, catalog severity and clinical effect. An evaluated pair covers that pair only. It does not establish a complete medication list or interaction coverage. |
| Recorded allergy match | A verified, dated positive allergy label. Uses the exact label or existing catalog-alias matcher shared with the legacy assessment. It assigns no new severity and infers no class or ingredient relationship beyond that matcher. |
| Documented condition | A verified and dated recorded condition. Uses the existing condition contraindication lookup. Missing context cannot be treated as an absence of contraindications. Disabled catalog rules remain disabled. |
| Renal context | A verified dated eGFR with an exact compatible unit and explicitly supplied serum specimen context for this narrow adapter. It checks the latest result against the existing chart assessment's unit, range and 30-day recency convention. Missing dates, specimen, incompatible units, conflicting latest results and stale evidence withhold the check. The only lab-dependent output is from the existing metformin eGFR rule. It derives no eGFR from creatinine and adds no cutoff or dose guidance. |
| Other safety domains | Hepatic, combination-product and duplicate-ingredient evaluation are outside this integration. Existing reconciliation discrepancies remain review prompts. |

The new integration calls individual rule functions. It does not call the combined medication assessment's scoring, outcome or recommendation path. The only change to the legacy path is sharing its existing recorded-allergy matcher.

Findings include stable IDs, patient scope, category, ingredients, separate exposure and clinical evidence references, catalog-versioned rule ID, severity where supplied by the existing rule, and a clinician-review requirement. Check dispositions distinguish evaluated, not performed, insufficient evidence and conflicting evidence. Each report and finding states that **absence of a finding does not establish medication safety**.

## Verification

| Test run | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Backend and Digital Twin with disposable PostgreSQL 16.13 | 298 | 0 | 8 | 35 |
| Authenticated PostgreSQL workspace | 3 | 0 | 0 | 23 |
| Non-root WSL safety, PostgreSQL and document composition | 25 | 0 | 0 | 116 |

The full suite includes 20 new synthetic safety tests and the extended PostgreSQL authorization and no-mutation case. Seven full-suite skips passed separately. Torch was unavailable. These runs do not establish target deployment readiness or clinical validation.

## Deployment and Phase 5A handoff

The existing database reader does not manufacture verified course IDs, allergy attestations, condition attestations, or eligible eGFR facts from legacy data. The explicit facts interface currently supports synthetic verification and future trusted adapters. It is not an HTTP DTO or an evidence verification authority. Plan an authorized same-snapshot adapter that preserves provenance, verification and present-versus-unknown distinctions. Phase 3B's publication requirements for specimen, timing and method remain open. Durable course identifiers, owner-approved database tables and grants, and a verified deployment remain prerequisites.

Phase 5A should agree on trusted evidence sources and clinician adjudication for incomplete or conflicting histories, then test the read-only integrated workflow under approved roles. Keep clinical routes, background processing, publication, prescribing, course changes and persistent Twin updates disabled unless separately approved.
