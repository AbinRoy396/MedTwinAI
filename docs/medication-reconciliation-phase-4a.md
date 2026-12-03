# Phase 4A read-only medication reconciliation

Phase 4A adds internal evidence reconciliation and medication safety input preparation. It registers no routes and makes no clinical, Digital Twin, medication-course or prescribing changes.

## Evidence and provenance

The [reconciliation engine](../backend/app/medication_reconciliation.py) accepts typed, trusted, patient-scoped evidence and an explicit offset-aware assessment time. Its immutable view preserves the evidence source and event ID, documented medication and ingredient, regimen, effective dates and original precision, evidence timestamp, review identity, correction references and missing fields. Source IDs are scoped by patient, kind and source. It returns a deterministic snapshot identifier and review discrepancies. It does not infer a dose, frequency, strength, route, formulation or duration.

| Evidence category | Meaning in this view |
| --- | --- |
| Clinician-authored prescription | An order. It cannot establish current use, dispensing or a confirmed active course. |
| Medication course | A documented regimen. Confirmation requires verified evidence and an explicit durable course ID. |
| Patient-reported use | Reported use with its own provenance. It does not establish a clinician order. |
| Dispensing | A dispensing event. It does not establish adherence or an active course. |
| Historical mention | A past reference, without an active-course conclusion. |
| Document extraction | Source evidence. An accepted clinician review verifies the extracted finding and cannot make it an order or a course change. |

The [evidence adapters](../backend/app/medication_evidence.py) read existing Digital Twin medication rows and explicitly selected document candidates. The existing history labels and declared prescriber are retained as chart provenance. They do not supply a durable course ID or verified disposition. Naive legacy date fields lack a trustworthy exact offset and are left unknown. Exact catalog names may identify an ingredient. Similar names, display strings, formulations and strengths are never merged. Unchanged legacy rows get a deterministic content identity with no cross-version linkage. Unstructured legacy notes and patient reports are not recast as prescriptions or dispensing.

The PostgreSQL reader is internal only. It reuses the patient workspace lock, clinician session and current assignment checks, and checks scope and expiry before reading a selected candidate. It reads chart and candidate evidence in one transaction and rechecks access before returning. Unassigned clinicians and researchers cannot retrieve the view. The response contains structured evidence and page/anchor IDs, without raw extraction lines, private blob references, notes or original bytes. It reads the current authorized candidate snapshot. It does not reconstruct replaced document review snapshots at arbitrary historical times.

## Status, correction and discrepancy semantics

- Exact instants use inclusive course starts and exclusive stops. Day-only dates remain day precision. Near an effective boundary where the time zone or instant is unknown, the engine defers classification.
- A verified stable course with an established start and no effective stop can be classified active. Completed and discontinued courses require an explicit matching outcome and an effective end. An end date alone does not establish which outcome occurred. A confirmed active course describes chart status, not adherence.
- A correction must explicitly target an existing same-kind record with matching course and verification scope. Prior evidence remains visible with a supersession reference. Missing targets, forks and cycles are held as unresolved. The engine performs no name-based linking or closure.
- Identical event replays are deduplicated and reported. Different content under one identity fails closed. Distinct likely duplicate records remain visible. A same-course disagreement in explicitly documented doses, strengths, routes, formulations, frequencies, dates or statuses is flagged. An order and patient report with the same exact ingredient can be compared for explicit regimen differences without treating them as the same record. Parallel active courses with an identical ingredient remain separate and require reconciliation before safety use. Discrepancies provide review prompts rather than medication-error determinations.

## Safety-input compatibility

The existing medication assessment accepts a proposed name, current medication names, conditions, labs, vitals and patient-specific context. This adapter returns confirmed catalog identifiers paired with evidence IDs, uncertain evidence IDs and clinical context gaps. It withholds ambiguous exposures associated with unresolved discrepancies, holds unknown identities for review and leaves reconciliation-only evidence unconfirmed. It does not populate an assessment request with a partial current-medication list, infer the absence of contraindications, or call safety analysis. Complete chart, allergy, renal and hepatic context still needs to be assembled by an authorized downstream workflow. Existing medication rules are unchanged.

## Verification

| Test run | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Backend and Digital Twin with disposable PostgreSQL 16.13 | 278 | 0 | 8 | 35 |
| Authenticated PostgreSQL workspace | 3 | 0 | 0 | 23 |
| Non-root WSL reconciliation and document composition | 27 | 0 | 0 | 116 |

The full suite includes 22 new pure reconciliation cases and one PostgreSQL authorization and read-only case. Seven full-suite skips passed separately. Torch was unavailable. These synthetic runs did not verify the intended deployment or its database roles.

## Database and frontend handoff

- Approve durable patient-scoped course and evidence identities with explicit authorship, medication type, formulation/strength fields, start/end precision, disposition and correction links. Preserve distinct same-name courses and require an explicit course target for any future mutation. Confirm how structured prescriptions, dispensing and patient-reported use enter the trusted history before enabling the relevant adapters.
- The clinical publication handoff from [Phase 3B](longitudinal-health-trends-phase-3b.md) still requires authoritative specimen, collection timing and measurement-method fields. Persist explicitly verified values alongside the observation and its provenance, with unknown values kept null. Preserve them across corrections and receipt validation. Do not derive them from OCR/parser method, a generic label, a document receipt time or an adjacent observation. Keep cross-observation comparisons withheld until verified context establishes comparability.
- Target schema approval, scoped role grants, and the approved PostgreSQL row-lock mechanism from [Phase 2D.1](deployment-foundation-phase-2d.1.md) remain dependencies. No frontend or migration files were changed. A future authorized UI should distinguish course, order, dispensing, reported use and document evidence, and present discrepancies for adjudication.

Phase 4B should agree on durable identities and evidence submission, then exercise authorized read-only reconciliation against approved synthetic deployment data and adjudication workflows. Keep document activation, chart writes, autonomous prescribing and medication-course mutations outside this integration.
