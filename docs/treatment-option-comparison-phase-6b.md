# Clinician-supplied treatment option evidence comparison, Phase 6B

The internal [treatment option comparer](../backend/app/treatment_option_comparison.py) builds side-by-side
evidence for options entered by an assigned clinician. It uses one [Phase 6A evidence
snapshot](clinical-evidence-layer-phase-6a.md). No production API, chart persistence, model inference,
medication order, or clinical feature activation was added.

## Clinician-supplied contract

`PostgresTreatmentOptionComparer.compare(session_token, patient_id, request, *, candidate_refs=())` is the
authorized entry point. The service revalidates the typed request and asks Phase 6A for one capture. The session
and patient are boundary arguments, not option fields. Optional medication-candidate references use Phase 6A's
existing patient/document/candidate validation.

- `ComparisonRequest.options` accepts an ordered tuple of two to ten `TreatmentOption` entries. The option
  ID must be unique within the request, 1 to 64 characters and composed of letters, digits, periods, underscores
  and hyphens, starting with a letter or digit.
- Each option has a display name, an explicit kind (`medication` or `other`), optional treatment detail
  text, rationale, supplied reference labels, and separately supplied observation event IDs. Text is bounded and
  printable. Observation IDs are canonical UUIDs and duplicates are rejected within an option. There are at most
  12 entries in each reference field. Supplied reference labels are opaque text and are never fetched.
- A medication option requires one named `ProposedMedication` record. Strength, dose, route, frequency,
  formulation and duration remain as supplied, with missing details reported. A non-medication option cannot carry
  a medication record. Malformed medication lists, unexpected fields, invalid types and ambiguous request structures
  fail validation. Unknown single product labels and known combinations are returned as unsupported mappings.

## Comparison output

The result carries the patient ID, composite source snapshot ID, clinical snapshot ID, capture time and a
deterministic comparison fingerprint. The fingerprint depends on the snapshot and the ordered request, including
the clinician-supplied text. Identical inputs over the same capture replay identically. A new live capture has
its own point-in-time identity. The fingerprint is neither a capability nor an authorization token.

The result preserves clinician display order. Each option contains the supplied content separately from verified
observations, documented medication records and references to existing safety findings. Per-option fields contain
missing information, conflicts, unsupported evidence, unsupported claims, checks not performed and source IDs.
Model readiness is included once as global context with seven model IDs, release versions, statuses and blockers.
No assumption is made about whether a disease model is relevant to a treatment. No numerical option score,
ranking, winner, recommended option, or comparative efficacy appears in the contract.

## Evidence matching and provenance

- The option can explicitly cite committed observation IDs. Matching only consults the captured patient timeline.
  A missing or another patient's ID yields the same unavailable result. The service does not follow that reference
  into another chart or read a document. Matching rows preserve clinical date and precision, unit, verified status,
  receipt and review provenance, and source anchors. A reciprocally linked same-code correction can be shown
  alongside its predecessor. Current eligibility follows the captured latest view. Conflicting measurements and
  missing specimen, timing or method stay visible and do not establish a treatment association.
- Medication matching uses the existing catalog's exact identifier, generic name or alias. The match is at the
  ingredient level and implies no dose, formulation, product or therapeutic equivalence. Combination products,
  ambiguous aliases and unmapped identities cannot establish a match. Matching documented rows retain their
  existing course, prescription, historical, reported, discontinued, candidate or unknown status. Candidate
  evidence is returned only if available in the authorized Phase 6A capture.
- Phase 4B checks may appear as context only when the original check references an eligible, current,
  clinician-verified matching course with a durable course ID. Existing rule IDs, severity and supporting
  evidence remain tied to the documented exposure, including relevant co-medication or cited clinical facts.
  Negative or uneventful checks do not enumerate unrelated partners or unrelated clinical facts. A finding-free
  check does not establish medication safety.
- No Phase 4B exposure is created from an option. The comparator does not run a hypothetical medication rule,
  extrapolate a prior rule result to a proposed dose, or write a prescription. Existing charts lack complete course
  identity and authoritative allergy, condition and renal context. The service identifies these and other safety
  gaps, including incomplete hepatic coverage. All seven disease models remain blocked from clinical inference.

## Authorization and snapshot consistency

The comparer accepts only the existing internal reader as its source. Phase 6A validates the clinician role, session,
and current assignment under a single PostgreSQL REPEATABLE READ transaction. It revalidates before the capture ends
and fails closed if the snapshot or referenced candidate is unavailable. The comparer only assembles a result after
that authorized read and checks binding of the clinical, medication, trend and model-readiness data. It never
independently fetches components or sends option content to any service. Comparison outputs are in memory only
and must be treated as patient-sensitive. Clinician text is not interpreted, escalated to verified facts, or logged
by this implementation.

## Phase 7A handoff

1. Agree on a versioned request and response schema that preserves the distinction between immediate clinician input
   and source-bound evidence. Keep status and unsupported reasons visible alongside each option.
2. Review an authenticated clinician-only endpoint, output allowlists, maximum reference and response sizes,
   authorization, audit requirements, same-origin controls, sanitized errors and cache handling. Verify production
   PostgreSQL grants and assignment/session revocation with the intended deployment roles.
3. Treat user text and reference labels as plain text in a future frontend. Expose only the minimum scoped
   provenance needed for review. Independently approve any clinical mapping or proposed-medication safety contract
   before extending this evidence-only interface.
4. Keep production gates disabled while authoritative medication identities, clinical safety context, benchmark
   readiness and target deployment verification remain open.

## Verification

| Suite | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Backend and Digital Twin with disposable loopback PostgreSQL 16.13 | 376 | 0 | 8 | 35 |
| Focused comparison, clinical evidence, safety and model readiness | 72 | 0 | 0 | 3 |
| Separate authenticated PostgreSQL workspace | 3 | 0 | 0 | 23 |

There are 17 new comparison cases across
[test_treatment_option_comparison.py](../backend/tests/test_treatment_option_comparison.py) and
[test_treatment_option_comparison_postgres.py](../backend/tests/test_treatment_option_comparison_postgres.py).
The PostgreSQL cases exercised committed provenance, selected unverified medication evidence, cross-patient denial,
session expiry, assignment revocation, concurrent correction and unchanged ledger, prediction, document and Twin
state. The three workspace skips passed in a separate synthetic PostgreSQL environment. Four opt-in Linux
deployment cases were not run in this Windows environment, and the optional Torch artifact case skipped because
Torch was unavailable. The tests establish internal software behavior. Target deployment and clinical effectiveness
remain unverified.

## Verification before Phase 7A

The current-checkout baseline was rerun before subsequent implementation using Windows Python 3.12 and disposable
loopback PostgreSQL 16.13. It reproduced 376 passed, 0 failed, 8 skipped and 35 warnings. That baseline includes
the Phase 6B comparison cases and satisfies the prerequisite for API contract preparation.
