# Phase 12 medical ingestion report

## Implementation and scope

Phase 12 adds an isolated FastAPI router and PostgreSQL-backed attachment service for JPEG, PNG and a bounded DICOM Part 10 profile. It reuses workspace authorization, scoped PostgreSQL locks, document audit events, private file storage and the shared orphan reconciler. PDFs still use the existing document workflow. HTTP ingestion now checks the PDF signature before quarantine. Parsing, quarantine states, size and worker limits, clinician review and publication eligibility follow the existing workflow.

The main application does not mount the attachment router. Isolated synthetic tests construct it directly with the PostgreSQL repository, storage adapter and retention policy. No additional dependencies are required for ingestion. Raster verification uses existing Pillow. GPU and Torch are unnecessary for this path. Uploaded bytes do not feed health history, Digital Twin state, active medication courses, OCR, or diagnosis.

## Database and operations

Apply migration 009 with the existing owner-controlled migration runner after migrations 001 through 008, then reapply the workspace and worker grants. The migration adds scoped medical file, study and series tables, a patient/content uniqueness constraint, global study/series/SOP identity constraints, and patient listing and series indexes. Workspace can register studies/series/files and change conflict state only on existing file rows. The worker can read opaque attachment references for shared orphan cleanup. The application authorization transaction holds the existing session and assignment locks. The scoped SQL lookup also checks patient and file IDs together.

Use an operator-provisioned encrypted private POSIX volume outside any served tree. The existing storage adapter requires a service-owned 0700 directory, creates 0600 originals, and uses opaque, authenticated patient/file references. Neither the storage root nor keys are returned in the API. Use a separate managed scope key and coordinate encrypted PostgreSQL and file backups. Keep database snapshots, file snapshots and key escrow consistent. Verify restores by checking every restored reference and SHA-256 before serving reads. Existing Windows test storage is a synthetic fixture and provides no Windows deployment assurance.

Media validation uses a request envelope cap before multipart parsing and checks per-file bytes, MIME, extension and format. Multipart parts stay in bounded memory instead of anonymous host temp storage. Raster decoding validates single frames and enforces 4096 pixels per axis and 12 million total pixels. The response exposes selected technical fields only. Original DICOM and camera files can retain identifying metadata, visible identifiers or text in pixels. Download requires patient assignment, digest and byte-count verification. Serve via attachment with a generic filename, sandbox and no-store. Client-side caches and telemetry should exclude original bytes and clinical identifiers.

Files are staged on the private volume during the metadata transaction. File metadata and audit actions commit together in PostgreSQL. On failures, a new scope-locked transaction checks whether each staged original was committed before removing it. If the outcome cannot be established, the existing reconciler can remove unreferenced objects after a grace period. PostgreSQL and the filesystem have separate durability domains. Expiry makes attachments unavailable but does not automatically purge referenced originals in this phase. A deployment needs a retention deletion workflow coordinated with backups and holds.

## DICOM and conflict handling

The parser accepts flat, definite-length Explicit VR Little Endian Part 10 objects within the configured byte limits, 256 KiB for metadata and 4096 elements. It checks file and dataset identifiers, allows absent optional tags, and preserves study, series and instance relationships. Pixel Data presence is a structural indication. Pixels are never decoded, and no assurance is given that an object is a usable image or a complete study. Compressed or implicit transfer syntaxes, sequences, unusually large studies and non-Part-10 objects fall outside the profile. There is no full IOD conformance check. The original remains private and may contain sensitive source metadata. [DICOM PS3.10 file format](https://dicom.nema.org/medical/dicom/current/output/chtml/part10/chapter_7.html).

When a Patient ID tag is present, it must match the selected local patient identifier exactly. A mismatch is rejected without echoing the tag. External namespace mapping needs a separate design. Cross-patient study or series reuse and conflicting SOP content are rejected. Identical bytes and category replay the same record within a patient. A clinician can flag a retained file to block download. There is no automated flag resolution, reassignment, or content replacement.

## Activation and Phase 13

For synthetic development, run the test commands below against isolated loopback PostgreSQL 16 and use the frontend handoff as the API contract. Before activating the attachment router in an application, verify effective runtime grants on the intended deployment, encrypted backup and restore, retention deletion and audit procedures, resource and request concurrency limits, and incident handling for unsupported or malicious content. This phase has no malware scanner, raster sandbox, OCR, clinical validation, or DICOM de-identification. Existing PDF worker isolation requirements still apply.

Phase 13 can build a separate synthetic OCR and review workflow against the attachment contract. It needs bounded worker isolation, source anchors, explicit extraction uncertainty, clinician review, and a publication path that retains patient scope and clinical provenance.

## Files changed in Phase 12

- Backend: `medical_file_validation.py`, `medical_file_service.py`, `medical_file_routes.py`, `document_routes.py`, `document_postgres.py`, `workspace.py`, and `clinical_grants.py` in `backend/app/`.
- Migration: `backend/migrations/009_private_medical_files.sql`.
- Tests: `backend/tests/test_phase12_medical_files.py` and `backend/tests/test_document_integration.py`.
- Documentation: this report and `docs/FRONTEND_API_HANDOFF.md`.

## Reproduction

Run from the repository root with the project's backend dependencies and a disposable PostgreSQL 16 instance bound to loopback. Set `MEDTWIN_DOCUMENT_TEST_DATABASE_URL` to its test URL. The fixtures create and remove isolated schemas. Do not target the application's local workspace database.

```powershell
py -3.12 -m pytest backend/tests/test_phase12_medical_files.py backend/tests/test_document_integration.py -q
py -3.12 -m pytest backend/tests ai/digital_twin -q -rs
```

For authenticated workspace verification, use a fresh synthetic database on loopback. Set `DATABASE_URL` to that database, set `MEDTWIN_AUTH=1` and `MEDTWIN_STORAGE=postgres`, and add the repository and `backend` to `PYTHONPATH`. Initialize it using `python -c "from app.postgres_store import migrate; migrate()"`, then run `python -m pytest backend/tests/test_phase11_workspace.py backend/tests/test_workspace.py -q`.

For non-root POSIX verification, set `MEDTWIN_DOCUMENT_LINUX_DEPLOYMENT_TEST=1`, use disposable loopback PostgreSQL 16, and run `test_document_deployment.py`, `test_phase8_synthetic_pilot.py`, `test_phase12_medical_files.py`, and `test_runtime_hardening.py` from `backend/tests` as a non-root user with Bubblewrap available. The attachment tests use the real POSIX storage adapter in this environment. Checks use application test clients and synthetic fixtures.

## Verification results

| Suite | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Windows backend and Digital Twin, with loopback PostgreSQL 16 document integration | 407 | 0 | 14 | 39 |
| Authenticated PostgreSQL 16 workspace and Phase 11 APIs | 7 | 0 | 0 | 23 |
| Non-root WSL, PostgreSQL 16, real POSIX storage, PDF deployment, synthetic pilot and runtime hardening | 27 | 0 | 0 | 13 |

The separate runs cover the seven authenticated workspace skips and six Linux-only skips from the Windows run. The optional Torch test remained skipped because Torch was unavailable. The suites overlap, so their totals should not be added. Coverage includes authorized and denied access with real PostgreSQL sessions and assignments, duplicate concurrency, cross-patient file IDs, storage and audit failure rollback, tamper detection, input limits, DICOM grouping, and preserved PDF extraction and review. No real patient data, live deployment validation, or frontend development was involved.
