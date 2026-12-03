# Phase 2B.1 secure document review

Phase 2A's 16 document tests passed before editing. Phase 2B.1 adds internal Python interfaces with synthetic tests. It registers no HTTP routes, persists no uploads and publishes no chart data.

## Service contracts

| Interface | Responsibility |
| --- | --- |
| `document_lifecycle.transition_document` | Validate state and expected revision, enforce the retention deadline, and return the proposed next document version. |
| `PrivateDocumentStorage`, `DocumentRetentionPolicy`, `verify_integrity` | Define scoped private staging, reads and purge for a future adapter. Verify SHA-256 on original bytes before extraction. Physical cleanup, retries and retention exceptions belong to the adapter. |
| `DocumentReviewService.submit`, `ReviewRepository`, `ReviewTransaction` | Resolve a workspace session to a trusted actor, check current clinician assignment and document ownership, validate the review, and submit a CAS commit proposal. |
| `ReplayScope`, `Replay`, `UploadReservation`, `upload_fingerprint` | Scope a key by patient, authenticated actor and operation. Upload fingerprints cover the bytes, kind, normalized media type and predecessor. Review fingerprints cover the document, candidate, expected revision, decision, note and corrected finding. |
| `prepare_history_event` | Convert a trusted committed review into a proposed observation event. Preserve source evidence, original and corrected findings, reviewer, run, review and candidate identities, and date precision. |

### Lifecycle and authorization

The ordinary path is quarantined → queued → extracting → review required → reviewed. Quarantine, queue and extraction can fail or reject the document. A failed document can return to quarantine for a new extraction attempt. The operational adapter must enforce retry eligibility and budgets. A document can expire at its configured deadline from any non-expired state. An overdue document is already inaccessible for review before the expiry transition or cleanup has run.

The review boundary derives reviewer identity from a valid session through the transaction port and requires the assigned clinician-reviewer role. Administrators and researchers have no review permission. Assignment, document scope and retention checks precede replay or candidate access. Replays return the saved review after current access checks. A changed request under the same key conflicts. If another request wins the CAS, retry with the original key to retrieve the committed result or surface a conflict.

Clarification keeps a candidate open. Acceptance, correction with acceptance, and rejection close the candidate. The document becomes reviewed after every candidate in the active run is terminal. Each successful decision advances the candidate and document revisions; each correction requires a note and retains the exact original extraction snapshot. Previous decisions remain linked. Conflicts between source results require a separate reconciliation decision before publication. Verified medication or clinical-term evidence has no event conversion in this phase. Proposed observation events require a supported lab identifier and unit, finite value, reviewable evidence, and a valid clinical day or offset timestamp.

### Worker verification and platform limits

Tests exercise the real PDF subprocess with malformed, suspicious and over-budget compressed synthetic files. Fault injection covers timeout, worker termination, memory exhaustion and invalid worker replies. The wrapper rejects malformed output and unknown error codes with a generic failure. Linux configures CPU and address-space limits in the worker. This Windows test run exercised parser budgets and failure handling. Windows has no operating-system memory cap in this component, and this run did not verify Linux limit enforcement or live OCR. The worker still inherits OS privileges from its parent.

The backend and Digital Twin run finished with **128 passed, 4 skipped, and 34 warnings** using `python -m pytest backend/tests digital_twin/tests -q -rs --disable-warnings -p no:cacheprovider`. The skips were three authenticated PostgreSQL tests and one Torch test. Concurrent review tests used a test-only adapter.

## Database integration and Phase 2B.2 blockers

1. Build a transactional adapter around the existing workspace session and assignment data. Revalidate or serialize authorization, ownership, retention deadline and active run against review, replay and commit. Handle logout and reassignment races explicitly. Public errors should avoid disclosing other patients' documents.
2. Persist scoped document and active-run candidate IDs, immutable evidence, revisions and reviews. Atomically CAS both revisions, append the review and audit event, and write the unique replay record. Use the same document CAS for review, expiration and extraction-run changes. Make concurrent same-key attempts observable through replay. Enforce key uniqueness and fingerprint matching for upload reservation and persist its initial outcome with the document record. No database transaction guarantees were verified in Phase 2B.1.
3. Agree on approved private storage, quarantine, cleanup and legal holds. Test integrity on retrieval, retention across backups, deduplication within patient scope and authorization revocation. Verify unprivileged network-denied worker execution with OS memory limits and deployment-wide concurrency limits before enabling uploads.
4. Approve clinical terminology, conflict resolution, source retention and publication rules. Have the publisher fetch the committed review, confirm current scope and active lineage, then atomically write the eligible chart fact, provenance and audit record or an idempotent outbox. Keep course mutations separate. Verify rollback, retry and concurrent revocation with PostgreSQL before connecting routes.
