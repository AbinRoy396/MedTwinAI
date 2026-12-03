# Clinical decision-support evidence layer, Phase 6A

The internal [PostgreSQL reader and summary](../backend/app/clinical_evidence.py) compose committed clinical
history, descriptive trends, medication reconciliation, existing medication safety rules, and disease-model
readiness for one assigned clinician and patient. The reader is callable explicitly by internal code. There is
no new route, background task, feature flag, schema migration, clinical recommendation or prediction.

## Summary contract

| Field | Meaning |
| --- | --- |
| Patient and source snapshot IDs | Patient scope, composite source fingerprint and separate clinical and reconciliation fingerprints. The composite fingerprint binds those component fingerprints and any supplied trusted context. |
| Generation timestamp | UTC database capture timestamp. It is also the reconciliation assessment time. Identical evidence and capture time yield the same result. A later capture can change medication eligibility or freshness. |
| Verified clinical history | Complete verified timeline within the existing projection limit. Each row retains observation, original and corrected values, clinical date and precision, event and receipt IDs, reviewer, document/run/candidate IDs, page anchor IDs, and correction links. |
| Current and correction views | Phase 3A active and latest eligible observations remain distinct. Superseded entries remain in historical and correction views. Conflicts, unresolved successors and units that the existing state marks unsupported are visible. |
| Descriptive trends | Phase 3B groups by code, unit, specimen, timing and method. Counts, extrema and change are reported only as the existing trend contract permits. Missing metadata, date limitations and incompatible series remain explicit. |
| Medication reconciliation | Phase 4A timeline with statuses, verification, effective dates, provenance, discrepancies and unresolved course IDs. Confirmed active, completed, discontinued, historical, reported, candidate, conflicting and unknown entries retain their distinct statuses. Prescriptions and verified extractions do not prove current use. |
| Medication safety evidence | Rule IDs, existing severity, review flags, scope, exposure eligibility, supporting evidence references and cited clinical facts, per-check status and limitations. No new rule evaluation policy is introduced. |
| Model readiness | Phase 5A readiness for all seven registry releases, including version, evidence status, feature gaps, incompatible evidence, unsupported mappings, artifact integrity and contract blockers. The heart contract mismatch remains explicit. Readiness states carry no patient risk scores. |
| Missing, conflicting and unsupported evidence | Typed issue collections with category, reason and source references. They supplement the component views without changing eligibility or assigning urgency. |

The presentation order follows clinical chronology and stable event IDs for observations, the reconciliation engine's
recorded-time and stable evidence-ID ordering for medication records, code and acquisition context for trends, rule
category and source IDs for safety checks, and model ID for readiness. Verification, completeness and incompatibility
are explicitly reported on the applicable records. They are independent of chronological order. Numeric trends have no
inferred direction of clinical benefit or harm. Document access is restricted to scoped metadata and existing extracted
structured fields. The summary carries no private document contents, OCR text, or storage references.

## Authorization and consistency

The reader acquires one PostgreSQL REPEATABLE READ transaction, the existing shared patient workspace lock and the
existing clinician authorization locks. Session validity, role and assignment are checked before and at the end of the
capture. For selected medication candidates it checks that the document belongs to the patient, is active, and that the
candidate and applicable review belong to the same document. The history reader applies one publication watermark,
reuses receipt and provenance validation, and derives current eligibility within the same transaction. Chart medication
data and candidate revisions use that same PostgreSQL snapshot. No independently fetched component responses are joined.

Concurrent changes cannot produce a mixed snapshot. Assignment revocation waits behind an authorized capture's
assignment lock, and subsequent requests reauthorize. Session expiration uses the database clock. Database or snapshot
failures return a stable service error without a partial summary. This path uses locking reads, so deploying it with
narrow database grants still requires the target-role verification described in Phase 2D.1. It performs no chart writes.
Artifact integrity is checked after releasing the capture transaction, because release artifacts belong to deployment
configuration rather than the patient database.

The [history projection](../backend/app/clinical_history_projection.py) and
[medication reader](../backend/app/medication_evidence.py) expose their existing scoped reads internally for reuse.
Their standalone entry points retain authorization and transaction boundaries. Source collection and assembly are separate
so the reconciliation, trend calculations and artifact checks do not prolong authorization locks.

## Medication safety and disease-model limits

The safety view preserves existing rule IDs, severity, cited evidence and check limitations from Phase 4B.
Catalog explanation text can contain treatment guidance and is not included in this evidence contract. In the
PostgreSQL flow, durable clinician-verified medication course linkage and authoritative structured allergy, condition
and renal context remain unavailable. No such facts are inferred from PDF extractions or legacy chart medication
rows. Synthetic tests may supply trusted facts only when both snapshot IDs match. Hepatic safety, duplicate therapy,
and combination exposure remain outside the current rule coverage. An empty findings list does not establish
medication safety.

All seven models remain blocked for clinical inference with current evidence. The heart schema and artifact mismatch
remains unresolved, the PDF workflow lacks verified acquisition metadata, and stroke and sepsis remain synthetic
demonstrations. Phase 5B's retrospective dataset results are evidence about model evaluation, with no patient-specific
mapping. No estimator or clinical threshold is invoked by the summary.

## Phase 6B handoff

1. Agree on authoritative course IDs and attested medication, allergy, condition and renal source contracts with the
   clinical and database owners. Preserve point-in-time provenance, units, precision and correction linkage.
2. Verify narrow database grants, session and revocation behavior, audited access and retention against the intended
   PostgreSQL deployment. Keep candidate selection explicit.
3. Agree on a clinician-facing evidence schema that preserves missing, conflicting, unsupported and not-performed
   states. Add only reviewed presentation and role-scoped access once contract and deployment reviews are complete.
4. Require independent scientific review for any future forecasting, probability display, or treatment guidance. Keep
   clinical feature gates disabled pending that review.

## Verification

| Suite | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Backend and Digital Twin with disposable loopback PostgreSQL 16.13 | 359 | 0 | 8 | 35 |
| Focused evidence, medication and longitudinal PostgreSQL integration | 12 | 0 | 0 | 2 |
| Separate authenticated workspace on PostgreSQL | 3 | 0 | 0 | 23 |

The full run includes eight new Phase 6A cases. The focused run includes the new cases and existing component
regressions. Synthetic tests verified identical replay, corrections, incompatible units, missing dates, medication
discrepancies, safety rule provenance and blocked model readiness. PostgreSQL tests verified authorized receipt
projection, cross-patient candidate denial, expired-session denial, serialization with assignment revocation and a
consistent snapshot across a concurrent chart change. The existing ledger, predictions and Twin fixture checks
verified no writes from the summary.

Three full-suite workspace skips passed in the separate run. Four opt-in Linux deployment cases were not run in
this Windows environment. The optional Torch artifact test skipped because Torch was unavailable. No intended
deployment or clinical validation was performed.
