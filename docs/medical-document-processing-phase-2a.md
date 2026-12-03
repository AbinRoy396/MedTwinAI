# Phase 2A medical document processing

Phase 2A accepts synthetic PDF bytes through an internal Python interface. It returns unverified, source-linked findings for later review. The processor has no patient, chart, Digital Twin, medication mutation, storage, or HTTP dependency.

## Internal interface

- `ai.ehr.document_processing.validate_document(content, kind, declared_media_type)` returns `DocumentMetadata` with kind, detected media type, byte count, SHA-256 and page count. It checks the same structural policy as extraction.
- `ai.ehr.document_processing.process_document(content, kind, declared_media_type, enable_ocr=False)` combines validation and extraction in one worker call. It returns metadata, a status, candidate dictionaries, per-page issue codes and original extracted page text in memory. Status values are `review_required`, `no_candidates`, `ocr_unavailable` and `unsupported_scan`. A result may contain candidates and page issues together. A `DocumentError.code` describes a rejected input or worker failure without exposing document text.
- `ai/ehr/_document_worker.py` is the private byte-in, JSON-out subprocess. `ai/ehr/document_findings.py` maps source lines to Phase 2 Finding shapes. The pinned PDF dependency is installed with `python -m pip install -r backend/requirements-demo.txt`.

## Document and extraction coverage

The pilot accepts `application/pdf` for lab reports, prescriptions and discharge summaries. It checks the declaration against PDF bytes, validates framing and parses in strict mode. It rejects encryption, parser warnings, reachable active content markers, external streams and selected unsafe filters. The synthetic pilot budget is 6 MiB, 20 pages, 100,000 extracted characters, 250 candidates and 12 seconds per subprocess, with additional traversal and decoding limits. Linux applies CPU and address-space limits. Windows uses the deadline and parser budgets and has no operating-system memory cap in this component. A separate process limits parser lifetime but shares the caller's OS privileges.

Text PDFs are the primary path. Optional OCR handles a simple single-image PDF page with insufficient native text when Pillow, tesserocr and local Tesseract language data are installed. Image-only PDF pages without OCR return an explicit status. PNG/JPEG uploads, multilingual OCR, complex layout, mixed image/text block recovery and arbitrary clinical formats are outside the pilot. See the upstream parser's documented controls. [pypdf security documentation](https://pypdf.readthedocs.io/en/stable/user/security.html)

The line-based grammar covers selected laboratory names and explicit numeric values and units, ISO day-only date labels, explicitly prefixed medication lines with optional labeled dose, route and frequency, and labeled diagnoses or clinical terms. Codes are local pilot identifiers. Unsupported units and raw values survive in evidence. There is no unit conversion or correction of suspicious OCR decimals. Conflicting values remain separate and are flagged when their dates overlap or are unknown. A prescription date is preserved as evidence and does not establish a medication effective date. A medication mention does not establish a prescription.

Every candidate has a provisional deterministic ID, an extraction status, a parser version, uncertainty flags and an explicit unverified status. Anchors include page, exact extracted line text, offsets in the returned page text and extraction method. Bounding boxes are null. Original text here means parser output, which can differ from rendered page text. OCR readings always require clarification. No recognized finding implies clinical correctness or medication safety.

## Teammate integration requirements

| Consumer | Boundary |
| --- | --- |
| Frontend and API | Bind the Phase 2 candidate envelope after persisting a run ID and scoped candidate IDs. Display incomplete-page issues, flags and exact evidence. Keep internal digests and full page text private, and require authorized review. |
| Database and storage | Authorize patient scope before intake and each read. Own quarantine and private blobs, byte-integrity checks on retrieval, upload idempotency, versions, retention, run provenance and append-only candidate/review revisions. Use persistent patient-scoped identities. The provisional extraction IDs are repeatable across identical inputs and unsuitable for authorization or global database uniqueness. |
| Medical history and Digital Twin | Add an explicit promotion boundary only after verified review. Check units, dates and conflicts independently and commit provenance and audit with accepted facts. Preserve source precision and leave unsupported or ambiguously timed values out of derived state. |
| Medication reconciliation | Present extraction as evidence with its distinction between prescriptions and mentions. Apply any future course mutation only through an authorized action targeting a stable course ID. |

## Synthetic verification and Phase 2B

`backend/tests/test_document_processing.py` generates native-text, scanned, encrypted, malformed and inert active-content PDFs in memory. It covers multiple lab values, units, missing dates and doses, uncertain medication names, conflicting values, anchored source text, repeatability, OCR text errors and safe failures. The missing-OCR path is tested. Real Tesseract recognition requires a separately provisioned and verified runtime.

Run `python -m pytest backend/tests digital_twin/tests -q -rs --disable-warnings -p no:cacheprovider`. This run finished with **102 passed, 4 skipped, and 34 warnings**. It includes 16 new document tests. Three skips require authenticated PostgreSQL and one requires Torch. The optional live OCR runtime was unavailable.

1. Confirm the final API and persistence contracts, including limits, role rules, retention, and authoritative terminology. Maintain the Phase 1 read shape during frontend migration.
2. Connect the processor to authorized upload, private quarantine and persistent extraction runs. Add a non-networked, unprivileged worker environment with a hard memory cap and bounded total concurrency before making uploads available. Verify parser dependency updates and run tests in that deployment environment.
3. Implement clinician review with revision checks, append-only decisions, and transactional publication and audit. Add separate tests for duplicate upload and replay, revocation during review, and retention behavior.
4. Validate normalization and OCR with approved synthetic documents, then integrate eligible reviewed observations with the history and Digital Twin. Keep medication changes on the separate course action flow.
