# Phase 2C.2B committed laboratory history projection

`PostgresClinicalHistoryProjection` is an internal read-only adapter. No production route, application startup path, worker, publication service or Digital Twin calculation calls it. The existing medical history array and all activation gates remain unchanged.

## History and authorization

`page(session_token, patient_id, limit=50, cursor=None)` returns `HistoryPage(items, next_cursor)` with a maximum of 100 items per call. It joins committed receipts, event rows, scoped provenance, accepted review and candidate evidence. The reader reconstructs the proposal from trusted source rows and checks the event identity, revision, date fields, payload, receipt and fingerprint. Uncommitted, incomplete and invalid records are excluded. The receipt ID is the event UUID within its patient scope, matching the existing receipt primary key.

The service checks the clinician session and current assignment on every call and before returning, under the existing patient workspace and authorization row locks. Researchers, administrators and out-of-scope clinicians have no access through this interface. Output includes the patient, event and receipt IDs, clinician verification, linked review and candidate IDs, values, clinical units, date and precision, publication timestamp, correction status and source page/anchor identifiers. Document bytes, extraction text, review notes, and storage and parser internals are outside the response. The parser version and quality flags remain attached to the observation.

## Chronology and correction identities

Sort by clinical time then event UUID for deterministic ties. A day-only value uses its UTC day boundary as a sort key only. The response preserves day precision. Undated or invalid publications cannot supply a clinical observation and are excluded. Each page starts from a patient-scoped publication sequence watermark and an opaque signed cursor. Tokens expire after five minutes and carry no clinical dates. Later commits have higher sequences within that patient scope, even when their clinical dates are backdated. Correction links on an open page sequence reflect the same watermark. Paging scans a bounded number of raw rows, so a page can be short when invalid records are skipped.

The original and each correction retain distinct event UUIDs. A valid predecessor must be a scoped, committed ledger event for the same lab code and immediately preceding revision. A successor is shown only if it is a valid committed correction. A broken or excessively deep chain is marked unresolved, with no Twin eligibility. An explicitly imported legacy-only correction reference is marked unresolved without linking it to a similar observation. UUID-shaped values that lack a matching persisted correction relationship are invalid. The old history projection's generated measurement IDs and legacy row positions are not durable correction identities.

Future legacy adoption needs a reviewed mapping from patient and immutable upstream record identity to durable history identity, with source version, actor, decision and time. Until that exists, require adjudication for legacy matches and keep the source data and audit trail intact. Do not crosswalk records from matching values, dates, labels or display IDs.

## Digital Twin candidate contract

`current_twin_candidates(session_token, patient_id, event_ids)` accepts up to 100 UUIDs, deduplicates repeated IDs and reads a fresh patient-scoped snapshot. It only returns supported clinician-verified lab observations with committed receipts and current, resolved correction lineage. It rechecks chart conflicts, including changes since publication, and defers when relevant history cannot be validated. Superseded observations remain in history and are excluded from current Twin candidates. An older pagination cursor never determines current Twin eligibility.

The candidate preserves original units, documented dates and precision, normalized finding, prior evidence values and uncertainty flags. Missing or invalid required values cannot become a candidate. Missing values in original evidence and warnings remain visible where a clinician supplied a valid correction. The adapter writes no Twin state and performs no unit conversion, prediction, model update or medication-course change.

## Database owner handoff

Apply only after owner approval, along with the Phase 2C.2A ledger constraints and least-privilege grants. The disposable SQL test fixture is outside the migration runner.

1. Add `publication_seq bigint GENERATED ALWAYS AS IDENTITY (NO CYCLE CACHE 1)` with unique, increasing assignments. Every ledger writer must take the existing exclusive patient lock before allocating its sequence and commit the event, provenance and receipt together. Projection readers take the shared form of that lock before reading the high watermark. Keep records immutable for cursor lifetime, prohibit sequence reset/reuse and invalidate cursors on secret rotation or a ledger rebuild.
2. Add `effective_day date` and `effective_instant timestamptz` with mutually exclusive values. New approved publications require one value. Migrate existing committed rows from their verified precision and payload, leaving inconsistent or undated rows quarantined. Do not synthesize timestamps. The writer now supplies the typed date columns.
3. Index patient plus sequence for watermark selection, and patient plus `COALESCE(effective_instant, effective_day::timestamp AT TIME ZONE 'UTC', 'infinity'::timestamptz)` plus event ID for chronology. Keep the scoped predecessor/successor uniqueness and full provenance and receipt foreign keys. Review query plans with synthetic volume before activation.
4. Grant the reader access only to needed event, receipt, provenance, review and history data and the existing authorization lock queries. Do not grant publication, chart or medication write permissions to this adapter.

## Deployment distinction and next phase

The integration tests use synthetic data on a disposable PostgreSQL 16.13 schema. The approved migration, target grants, target data integrity, Docker deployment and public-facing authorization are outside that verification. Phase 2B.2C established a separate synthetic WSL composition baseline, not approval to activate. The independently runnable non-root WSL component probe covers storage and worker bounds, not the complete target stack.

| Verification | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Backend and Digital Twin regression, including 13 new PostgreSQL projection cases | 197 | 0 | 8 | 35 |
| Authenticated PostgreSQL workspace, separate run | 3 | 0 | 0 | 23 |
| Non-root WSL storage and worker component probes | 5 | 0 | 0 | 0 |

The regression skips were three workspace cases that passed separately, four opt-in Linux composition cases that were not rerun, and one Torch case because Torch was unavailable. The WSL component probes do not replace the Linux composition tests or verify Docker.

Next, approve and apply the schema contract, validate immutable source mappings and publication chronology, and verify projection performance, authorization and receipt retention in the intended loopback deployment. Only then review gated wiring into the history read path. Keep publication, document processing, medication-course writes and automatic Twin updates disabled unless separately approved.
