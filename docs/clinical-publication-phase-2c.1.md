# Phase 2C.1 clinician-verified publication preparation

Phase 2C.1 adds an internal, read-only preparation service. It registers no routes, writes no clinical history, and has no production publication adapter. The document routes and scheduler remain disabled. A prepared event is an eligible proposal, not a published observation.

## Eligibility and mapping

`ClinicalPublicationPreparation.prepare` resolves the session through a trusted snapshot reader. It requires the clinician-reviewer role, current patient assignment, and the identity that signed the review. It checks the patient/document scope, expiry, review and candidate identities, active candidate run, terminal acceptance, exact reviewed revision and preserved extraction snapshot. The reader must return candidates only from the active extraction run. Pending, clarification, rejected, stale and foreign findings fail closed.

The mapper reuses Phase 2B.1 finding validation and only accepts supported laboratory observations with normalized values, recognized unit spellings, source anchors and explicitly dated clinical time. Day-only values retain day precision. Instant values retain their original offset. A declared correction needs a reviewed replacement and a clinician note. Correctable extraction warnings remain on the proposal. Unresolved source conflicts and unsupported warnings block it. Medication and clinical term reviews provide evidence without producing lab proposals.

`PublicationPlan` provides proposal eligibility, conflict details, expected document and candidate revisions, and an optional existing publication receipt. Its `lab_result` event carries patient, document, run, candidate and review identity, reviewer and review timestamp, original and corrected finding, clinical date precision, source anchors, parser version and quality flags. Its event ID is a deterministic UUID derived from patient, document, candidate and review. A fingerprint covers the whole proposal including its explicit correction target. A committed receipt with the same fingerprint replays after authorization and current-revision checks. A different fingerprint for the same event ID is a conflict.

## Observation conflict policy

- Compare scoped chart observations with the same approved lab code. At matching documented times, equal values and units are possible duplicates. Differing values are flagged, including contradictions across different documents. Unit mismatches are reported without conversion.
- Existing missing or invalid dates remain unresolved. Day-only versus timestamp comparisons that may overlap are deferred, including adjacent UTC dates when the day has no timezone. A duplicate flag assumes no specimen identity. Dates and values are never inferred to clear a warning.
- A historical correction must explicitly name an active, same-patient event for the same lab code. The proposal records the link and leaves the prior event intact. The named target may differ in value or unit. Other conflicting observations still block the proposal. The eventual writer must record the clinician's explicit link and make competing corrections to the same predecessor conflict.

## Transaction and Digital Twin interfaces

The future `ClinicalPublicationTransaction.publish` operation must rebuild the plan from trusted rows. It must revalidate the session and assignment, source scope, active run, candidate/document revisions, and any correction target, and serialize chart comparison and idempotency against competing writers. It must insert the append-only history event, provenance links, an audit event and the publication receipt in a single transaction. Any failure must roll back those writes. The synthetic audit test exercises receipt visibility and failure handling with a test double. There is no PostgreSQL publication transaction to verify in this phase.

`digital_twin_observation` is a pure projection for a future trusted committed reader. It requires a matching committed receipt, a clinician-verified lab, intact provenance and no unresolved block. A superseded event is excluded from the current-input projection while its historical record remains available. The output preserves the clinical time, original and corrected findings and uncertainty flags. Missing or uncertain values remain in source evidence or pending review if ineligible. The projection performs no imputation, probability estimation, chart write or Digital Twin update.

## Verification

The 19 synthetic publication tests passed. The full backend and Digital Twin run, including the existing disposable PostgreSQL 16 document integration tests, finished with **168 passed, 0 failed, 8 skipped and 35 warnings**. Four skips require the opt-in Linux deployment profile, three require an authenticated workspace run, and one requires Torch. None of those skips represents an implemented PostgreSQL publication transaction.

## Phase 2C.2 plan and database dependencies

1. Have the database owner approve migrations for document persistence, append-only lab events and correction links, scoped publication receipts and provenance. Enforce unique event and review lineage identities and a single active correction successor. Restrict writes to approved transaction roles.
2. Implement the history snapshot adapter over all relevant chart sources. Preserve trusted clinical time precision, provenance and correction state. Agree on terminology, specimen linkage and handling of date precision before trusting comparisons across records.
3. Implement the publication transaction behind a disabled gate. Verify rollback on audit failure, concurrent duplicates and corrections, assignment revocation, timeline consistency and absence of partial writes on PostgreSQL before adding a route.
4. Connect a read-only committed-observation projection for Digital Twin eligibility after review of lineage and temporal behavior. Keep medication-course actions separate.
