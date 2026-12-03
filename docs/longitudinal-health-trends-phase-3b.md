# Phase 3B longitudinal health trends

This phase adds an internal, read-only monitoring layer over the Phase 3A longitudinal snapshot. It registers no routes, enables no clinical features, and does not update charts, Digital Twin persistence, medication records or risk models.

## Components and response contract

- [Trend engine](../backend/app/longitudinal_trends.py) accepts a patient ID and the trusted immutable `LongitudinalState`. It rejects a different patient scope and returns a `TrendSummary` with the source snapshot ID, series, withheld observations, correction references, missing measurement codes and limitations.
- [State builder](../backend/app/longitudinal_state.py) preserves optional verified specimen, collection timing and method labels. It keeps unknown context explicit, preserves the grain of clinical dates, and does not guess a single latest reading when distinctly documented observations share the latest effective time. Context-free observations keep their existing Phase 3A snapshot fingerprints.
- [PostgreSQL projection](../backend/app/clinical_history_projection.py) provides `load_trend_summary` internally. It loads history and eligibility under one patient-scoped publication watermark using the existing authorized read path. No live route calls it.

Eligible series use the existing eight lab codes and exact reported units from [Phase 3A](digital-twin-state-engine-phase-3a.md). A series has an ordered observation timeline, count, first and last references, permitted descriptive statistics, eligibility and limitations. Each observation retains its event, receipt, document, review and anchor references, and its clinical and publication dates. The summary has no document bytes or raw extraction lines.

## Comparability and calculation rules

| Condition | Behavior |
| --- | --- |
| Different code, unit, specimen, collection timing or method | Separate series. No conversions or unverified aliases. A known context difference can distinguish two same-time observations. Unknown context cannot establish distinct specimens. |
| Unknown specimen, timing or method | Keep the timeline and show why a comparison is unavailable. The current published PDF contract lacks these fields, so its real projected observations do not yield comparative statistics yet. Explicit context in synthetic tests enters through trusted projection-shaped inputs only. |
| One eligible observation | Count, first and last observation, and the observed minimum and maximum are available. Change and interval are absent. |
| At least two comparable observations | Report minimum, maximum and the signed last-minus-first difference in the original unit. Compute percentage change only for a positive baseline and a nonnegative endpoint when the result is finite. |
| Day precision | Preserve the documented calendar date. A comparable day-only series can show numeric change. Elapsed seconds and rates are absent. Mixed day and instant precision defers comparison, and exact instants can yield elapsed seconds. |
| Missing date or value, unsupported code or unit, conflict or unresolved correction | Retain the builder's explicit reason in withheld observations. Do not fill gaps or include those values in statistics. |
| Duplicate replay or superseded observation | Count a repeated event once. Keep the original and corrected evidence in correction history, and exclude superseded values from the measurement series. |

Numerical increases or decreases carry no interpretation of clinical improvement, deterioration or risk. Publication time is never used in place of a clinical measurement date.

## Risk feature readiness

The [readiness adapter](../backend/app/longitudinal_risk_inputs.py) covers all seven existing feature models. Its per-feature assessment reports the existing description, whether verified evidence is available, missing or incompatible, and explicit timing and specimen requirements where the repository documents them. Unspecified requirements remain unset. This assessment adds no feature mappings. It preserves Phase 3A's partial CKD evidence and validation against the actual feature fields and units.

Examples include the diabetes model's two-hour oral glucose tolerance plasma glucose, random blood glucose and serum creatinine for CKD, and fasting blood sugar and resting measurements for heart disease. A generic glucose or creatinine observation cannot establish that context. Neither lab data nor derived trends supply image inputs, demographics, clinical history or other required model fields. No existing model's complete feature contract is satisfied by this workflow. No prediction runs.

## Verification

| Run | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Backend and Digital Twin, including disposable PostgreSQL 16.13 | 255 | 0 | 8 | 35 |
| Authenticated PostgreSQL workspace | 3 | 0 | 0 | 23 |
| Non-root WSL trend tests and PostgreSQL composition | 25 | 0 | 0 | 116 |

The main suite contains 19 new synthetic trend tests and an extended real-PostgreSQL projection test. Seven skips passed in the separate WSL and workspace runs. Torch was unavailable. The PostgreSQL tests used disposable schemas and do not verify the intended deployment.

## Deployment dependencies and Phase 4A

A future read-only route should take patient scope from its path, require an active clinician-reviewer session and current assignment, and delegate authorization and snapshot acquisition to the existing projection. Preserve research restrictions, sanitized errors, no-store responses, and the current cap on full-snapshot rows. Expose only the reviewed internal response shape.

Database-owner approval, target role grants and lock permissions remain pending. The projection currently uses patient workspace locks and PostgreSQL locking reads for session and assignment checks. As documented in [Phase 2D.1](deployment-foundation-phase-2d.1.md), the lock reads require an approved narrow permission mechanism before using a strictly read-only role. Verify revocation and snapshot behavior again with those roles, and keep all production gates disabled.

Phase 4A should agree on authoritative specimen, timing and method vocabularies and how to capture them in verified publications. Then validate the read projection and trend behavior on the approved target with synthetic workflows. Keep risk inference, clinical decisions, and persistent Twin writes outside the read-only integration.
