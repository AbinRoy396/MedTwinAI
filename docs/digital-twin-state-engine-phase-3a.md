# Phase 3A longitudinal Digital Twin state engine

Phase 3A adds internal, read-only reconstruction from committed clinician-verified laboratory history. It adds no routes, background job, model invocation, state persistence, medication action or production activation.

## Components and input boundary

- [Longitudinal state builder](../backend/app/longitudinal_state.py) is pure Python. It takes a patient ID, trusted committed history projection rows and the eligibility IDs from the same read snapshot. It performs no database or model access. Status fields alone are not a substitute for validating a receipt at the source.
- [PostgreSQL history projection](../backend/app/clinical_history_projection.py) provides `load_longitudinal_state`. It uses the existing clinician session, patient assignment, receipt, provenance and conflict checks. History and current eligibility are read under one shared patient lock and publication watermark. It uses the existing keyset order across internal pages. The loader fails rather than silently truncating a snapshot after 4,096 scanned rows. Existing API response and cursor contracts remain unchanged.
- [Risk input preparation](../backend/app/longitudinal_risk_inputs.py) checks existing model schemas and reports partial features and missing or incompatible fields. It loads no model artifacts and runs no predictions.

## Measurements and state structure

The supported terminology is the existing committed lab vocabulary. Each series is keyed by code and exact reported unit. Values are never converted or inferred.

| Code | Accepted units |
| --- | --- |
| Glucose | mg/dL, mmol/L |
| HbA1c | % |
| Creatinine | mg/dL, µmol/L, umol/L |
| Hemoglobin | g/dL, g/L |
| Sodium and potassium | mmol/L, mEq/L |
| ALT and AST | U/L |

Blood pressure, weight and other existing legacy Twin measurements have no committed lab contract in this pathway. They remain unsupported inputs here. The pure builder retains unsupported or incomplete committed entries with reasons. The PostgreSQL projection excludes source records whose receipt, finding or provenance fails its validation.

The immutable state carries a patient ID, deterministic snapshot fingerprint, chronological history, active observations, latest eligible values, grouped series and completeness information. Each observation keeps its event and receipt IDs, document, candidate and review IDs, author, extraction run, page and anchor IDs, parser version, verification status, original and corrected values, publication time and correction links. The clinical date and precision are preserved. No source document text is included. Unsupported or withheld values remain distinguishable from eligible measured values. The state contains neither risk scores nor predicted findings.

## Chronology, corrections and replay

- Order by clinical time and stable event UUID. Day-only values have a UTC day boundary for ordering only. Offset timestamps retain their original value. Undated observations remain in history where available and cannot be active.
- Deduplicate exact event replays. Reject differing content for the same event or reused review identity across events. A mixed patient input fails before a state is returned. Same-time distinct records without specimen identity are withheld when duplicated or conflicting. Ambiguous day-versus-instant overlaps are also withheld.
- An accepted correction must link to its immediate same-code predecessor with a matching reciprocal link. A superseded value stays in history. Broken links, competing successors and unresolved legacy references cannot supply active inputs. A newer withheld observation can prevent exposing an older value as the current value. Missing data remains explicit.
- Identical trusted clinical inputs and eligibility decisions yield the same fingerprint regardless of input or page order. A new backdated observation can change the timeline and fingerprint without replacing the most recent measurement. A concurrent publication cannot split a PostgreSQL reconstruction across different correction states.

## Risk model contract

The adapter reads required feature names and Pydantic field constraints directly from the existing disease schemas. The only direct candidates in this phase are CKD sodium and potassium explicitly reported in `mEq/L`, and hemoglobin in `g/dL` as documented in the repository's CKD dataset and model cards. Values outside the contract are withheld. For example, fractional sodium cannot be rounded to satisfy the integer feature.

Generic glucose does not identify a random measurement or the diabetes benchmark's two-hour oral glucose tolerance test. Generic creatinine does not establish serum specimen. No mapping to those fields is enabled. Other models report their required features as missing in this phase. In particular, lab observations cannot supply an image input or make stroke or sepsis more than synthetic demonstrations. Feature evidence links the candidate back to its source event, receipt, document, review, unit and clinical time. No model has a complete feature set from this pathway.

## Verification

| Test run | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Backend and Digital Twin with disposable PostgreSQL 16.13 | 236 | 0 | 8 | 35 |
| Authenticated PostgreSQL workspace, separate run | 3 | 0 | 0 | 23 |
| Non-root WSL Linux composition and PostgreSQL state reconstruction | 6 | 0 | 0 | 116 |

The full suite includes 21 new pure state and feature-preparation tests and two PostgreSQL reconstruction tests. Seven full-suite skips passed in the separate Linux and workspace runs. Torch was unavailable. The PostgreSQL reconstruction cases verify backdated inputs, correction linkage, page-size independence, concurrent publication and unchanged Twin and medication snapshots. WSL tests used disposable PostgreSQL and do not verify the intended deployment.

## Remaining dependencies and Phase 3B

1. Complete database-owner approval and target deployment verification from Phase 2D.1. The tests use disposable synthetic schemas. Existing production gates remain disabled.
2. Agree on measured specimen, method and timing vocabulary and any additional verified vital signs. Define feature availability by assessment time before considering broader model inputs. Evaluate target data and scientific limitations separately.
3. Measure the bounded full-state read with target history volumes and agree on snapshot freshness and change notification behavior. Review a gated read-only integration before considering any change to persistent Twin state.
