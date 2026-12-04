# Phase 13 medical extraction and clinician review

## Source coverage

The existing PDF quarantine, isolated parser, document revision, review replay and clinical publication ledger remain the workflow for extraction. Migration 010 extends the ledger to reference a registered private JPEG/PNG report using its patient and file UUID. The linked document shares the original's digest, scope, reference and retention deadline. No copy is staged. The isolated API queues work; a trusted caller still runs a worker. Existing application gates remain disabled. DICOM and scan-only imaging categories retain Phase 12 technical metadata. The extraction route rejects these sources.

Native PDF text takes precedence on pages with nonblank embedded text. For blank text pages, optional local CPU OCR can read one embedded raster image. Photo OCR honors EXIF rotation, requires one image frame and uses the same worker process and tesserocr adapter. For Linux, provision Bubblewrap, Pillow, tesserocr, compatible Tesseract libraries and English trained data visible inside the read-only worker runtime. No external service, Torch or GPU is needed. The worker limits inputs to 6 MiB, up to 20 PDF pages, 4 million pixels per OCR image, 100,000 text characters and 250 candidates. The supervisor has a 12-second deadline, and Linux sets limits of 10 CPU seconds and 384 MiB of virtual memory. PostgreSQL serializes claims and caps active leases at four. Photo OCR fails closed when the non-root Linux sandbox is unavailable. Phase 12 image registration can accept larger dimensions than Phase 13 OCR.

The current OCR adapter does not deskew images, reconstruct page layouts, classify poor embedded text, or emit bounding boxes or calibrated confidence. It signals missing dependencies and empty/unsupported scans. Every OCR-derived finding is flagged for source checking. Raw characters and offsets are preserved when supported by the text protocol. Full pages are stored under the scoped extraction run, excluded from normal serialization and operational errors, and accessible through a separately audited route. Expiry maintenance clears full page text from expired runs. Reviewed evidence snapshots and their excerpts remain under existing ledger retention. Backup retention and encrypted-at-rest controls must be set for both originals and database data.

## Structured evidence

| Source | Captured where explicit | Limits |
| --- | --- | --- |
| Laboratory report | Original test name, numeric or textual/censored result, unit string, labeled or parenthetical reference interval, reported abnormal flag, specimen, method, laboratory, and separate typed collection, observation and report times | A line grammar handles explicit labels, simple tables and common numeric rows. Unknown names remain uncoded. Ambiguous fields stay flagged or available in raw text. Units are preserved without conversion. |
| Prescription | Name, strength, dose, route, frequency, duration, explicit start/end dates, prescriber and mention context | Semicolon-delimited labeled details. Page-level effective dates are withheld if multiple prescriptions make their scope unclear. No active course is created or changed. |
| Written radiology report | Labeled modality, body part, identifier, findings, impression, comparison and recommendations, with an explicit study date when available | Labeled statements and source lines only. Scan association and diagnostic interpretation remain Phase 14 scope. |
| Clinical note or discharge summary | Labeled diagnoses, allergies, symptoms, procedures, history and discharge instructions | Explicit assertion markers preserve common negation, suspicion, historical, family and ruled-out contexts. Free narrative and cross-line context need human review. |

Lab times use ISO day or timezone-aware instant precision. Explicit observation time takes precedence for a candidate's effective time, otherwise a same-page collection/specimen date can supply it under the existing workflow. Report, upload and verification times stay separate. Different specimen and method context is retained when checking apparent duplicate measurements. All raw source text is available for assigned review, including lines that do not fit a structured field.

## Authorization, review and publication

Both the isolated route and the PostgreSQL service check the authenticated clinician and patient assignment. Reads and mutations hold the existing session, assignment and document locks as appropriate. An attachment conflict flag blocks access to linked review and publication. A recognizable source-level Patient ID mismatch blocks acceptance, correction and publication. This is an exact check on explicit labeled IDs. It is insufficient to establish patient identity on an unstructured report.

Candidate IDs bind parser version, source digest and source offset. Candidate revisions and immutable review snapshots retain original anchors, correction notes, reviewer identity, timestamps, and review linkage. An OCR value requires explicit correction-and-confirmation against its original. Unknown observations can receive a review decision, while textual results remain in original evidence. The existing chart allowlist, unit checks, dated measurement requirements and conflict/correction rules still govern publication. The optional isolated publication route delegates to the existing transactional writer. It accepts eligible terminal reviews by their authorized reviewer, rechecks authorization, and returns the persisted receipt on replay. The existing clinical history projection consumes committed evidence without updating stored Digital Twin state.

## Migration and files

Apply migration 010 after 009 using the existing owner-controlled runner and reapply clinical runtime grants. It extends source/media checks, adds a patient-scoped attachment foreign key, and adds bounded page text on existing runs. This phase uses the existing private storage and archive; it adds no new chart or review table.

- Parser and worker: `ai/ehr/document_findings.py`, `ai/ehr/document_processing.py`, `ai/ehr/_document_worker.py`.
- Integration, review and gates: `backend/app/document_extraction_routes.py`, `document_integration.py`, `document_postgres.py`, `document_routes.py`, `document_review.py`, `clinical_publication.py`, `clinical_grants.py`, `medical_file_service.py`, and `workspace.py` under `backend/app/`.
- Database and tests: `backend/migrations/010_document_extraction_sources.sql` and `backend/tests/test_phase13_extraction.py`.
- Exact API contract: [Frontend API handoff](FRONTEND_API_HANDOFF.md).

## Remaining work before activation

Qualify the real OCR runtime with a labeled synthetic or properly approved corpus. The synthetic OCR adapter tests exercise orientation, scan fallback, parser output and review integration but do not measure Tesseract recognition. Assess false extraction and missing-field rates, low-quality and multilingual layouts, report-linked clinical identity, and correction usability. Verify deployment grants, encrypted backup and restore, protected operational logs, retention of both raw and reviewed evidence, and resource limits under sustained load. Phase 14 can begin isolated study/report contract work with synthetic inputs. Automatic matching and clinical activation remain gated.

Photo registrations are immutable source versions. Repeating extraction on a registered source does not schedule another successful run. A different image has a different file ID. The photo API does not infer a supersession relationship between images. Existing PDF predecessor and chart correction rules apply when a reviewer explicitly relates evidence. Existing lab-unit checks still decide chart eligibility for a physician-reviewed correction.

## Reproduction and verification

Run these suites with the existing dependencies and a disposable loopback PostgreSQL 16 database. Set `MEDTWIN_DOCUMENT_TEST_DATABASE_URL` for the document fixtures, which create temporary schemas.

```
python -m pytest backend/tests/test_phase13_extraction.py -q
python -m pytest backend/tests ai/digital_twin -q -rs
```

For authenticated workspace tests, migrate a separate disposable database and set `MEDTWIN_AUTH=1`, `MEDTWIN_STORAGE=postgres` and its `DATABASE_URL`; then run `backend/tests/test_phase11_workspace.py` and `backend/tests/test_workspace.py`. For the WSL run use non-root Linux with Bubblewrap, `MEDTWIN_DOCUMENT_LINUX_DEPLOYMENT_TEST=1` and loopback PostgreSQL. Run the Phase 13 suite along with `test_document_deployment.py`, `test_phase8_synthetic_pilot.py`, `test_phase12_medical_files.py` and `test_runtime_hardening.py`.

Synthetic workflow checks include reviewed PDF publication and idempotent replay, cross-patient denial, explicit source identity conflict, an audit failure that rolls back photo linkage, and retained original/corrected evidence for an OCR candidate. Separate runs through the actual non-root sandbox returned `ocr_unavailable` without candidates for scanned PDF, PNG and JPEG fixtures. Tesseract and its Python binding were unavailable in the verification environments. No OCR accuracy result is reported.

| Test run | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Focused Phase 13 with PostgreSQL 16 | 10 | 0 | 0 | 2 |
| Full backend and Digital Twin with PostgreSQL 16 | 417 | 0 | 14 | 39 |
| Authenticated workspace PostgreSQL suite | 7 | 0 | 0 | 23 |
| Non-root WSL, real POSIX storage and PostgreSQL 16 | 37 | 0 | 0 | 13 |

The separate runs cover 13 Windows skips, and the optional Torch check remains skipped. Results overlap across runs.
