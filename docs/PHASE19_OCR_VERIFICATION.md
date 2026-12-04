# Phase 19 local OCR verification

## Runtime and isolation

OCR ran locally in WSL Ubuntu 22.04.5 using an isolated CPython 3.12.10 environment at `/usr/local/share/medtwinai-phase19-ocr312`, Pillow 12.2.0, pypdf 7.2.0, and tesserocr 2.9.2. The tesserocr wheel reports its bundled Tesseract 5.5.1 runtime. The system `tesseract --version` command reports 4.1.1, with English data at `/usr/share/tesseract-ocr/4.00/tessdata`. The earlier isolated Python 3.10 OCR environment used `python3-tesserocr` 2.5.2 with the system Tesseract 4.1.1. No patient documents or external OCR services were used.

The newer wheel initially returned `ocr_unavailable`: its compiled-in language-data default did not find the Ubuntu 22.04 `4.00/tessdata` location. `open_ocr()` now checks the standard Tesseract 5, Tesseract 4.00, and generic system data directories before falling back to the compiled-in default. Three focused path-selection tests pass. The real application sandbox then successfully used the system English trained data with the wheel runtime.

Ubuntu's Bubblewrap is 0.6.1 and does not support the previous `--size` option. The sandbox uses a read-only `/tmp` tmpfs on this runtime, which denies scratch writes; a deployment test now explicitly accepts either `EROFS` from that stricter mode or `ENOSPC` from a size-limited writable tmpfs. The root filesystem and `/usr` remain read-only, and the test verifies the parser namespace and resource limits.

## Synthetic fixture results

The application OCR harness processed five synthetic fixtures through the real local sandbox: clean JPEG, EXIF-rotated JPEG, low-contrast PNG, one-page scanned PDF, and blank PNG. Four text-bearing fixtures yielded 0 character edits across 188 reference characters and 0 word edits across 26 reference words after the harness's whitespace normalization. Six expected lab fields were emitted and matched their expected values and source names (6/6; synthetic-fixture precision and recall were each 1.00 for this exact fixture set). These are small, constructed fixtures and do not estimate real-world medical document accuracy. Results were reproduced in the stable Python 3.12.10/tesserocr 2.9.2 environment after the data-path fix.

Unit/date handling matched the known fixture ground truth, including intentional absence: unknown Ferritin remained under its source name; scanned-PDF Sodium had no fabricated unit or date; and missing values remained unknown. The blank image returned `unsupported_scan` with no extracted result. Rotation and low contrast were exercised, but only the specific constructed samples are covered.

| Measure | Observed |
| --- | --- |
| Files | 5 |
| Text-bearing files | 4 |
| Reference character edits | 0 / 188 |
| Reference word edits | 0 / 26 |
| Expected lab fields matched | 6 / 6 |
| Unknown laboratory name preserved | Yes, Ferritin |
| Missing unit/date fabricated | No |
| Blank-image behavior | `unsupported_scan`, no result |

## Review/publication boundary

The opt-in live test `backend/tests/test_phase19_ocr_live.py` passed against a disposable, loopback-only PostgreSQL 16.16 cluster in WSL (**1 passed**). It verified that the real OCR candidate could not be accepted without correction; a clinician correction produced a publication event; a prescription candidate could not be published; and no medication course or Digital Twin change was created. Six opt-in WSL deployment/document/OCR tests passed in total. The full WSL backend and Digital Twin regression also passed: **430 passed, 0 failed, 15 skipped, 893 warnings**. These tests use synthetic documents and a synthetic patient only.

OCR candidates remain unverified until clinician review and publication. No OCR result was automatically published, no medication was automatically prescribed or activated, and no research OCR output was integrated as a clinical finding.

Reproduce the fixture run with `python -m scripts.phase19_ocr` in the isolated OCR environment. Reproduce the live test as a non-root WSL user with `MEDTWIN_REAL_OCR_TEST=1`, a supported Python environment, and `MEDTWIN_DOCUMENT_TEST_DATABASE_URL` pointed at a disposable loopback PostgreSQL 16 database.
