# Phase 28 backend end-to-end verification

| Verification | Result |
| --- | --- |
| Focused DICOM, association, integrated workflow, and grant tests | 25 passed |
| Full backend suite on disposable PostgreSQL 16.16 / WSL Python 3.12.10 | 456 passed, 0 failed, 23 skipped, 2,536 warnings, 205.29 seconds |
| Authenticated PostgreSQL workspace | 4 passed, 0 failed, 180 warnings, 12.88 seconds |
| Synthetic local OCR, clinician correction, and publication workflow | 1 passed, 10 deselected, 3 warnings, 6.06 seconds |
| All seven frozen research artifact replays | 7/7 direct replays matched in the existing Torch-enabled Windows environment |
| Research authorization and disabled-inference route checks | Passed in the backend regression |

All database-backed tests used the named disposable loopback database. OCR fixtures and patient records were
synthetic. The full suite's 23 skipped tests remain skipped; this report does not count them as passes. The
standalone Phase 26 replay attempt in WSL initially had two Torch import failures; the separate successful Windows
replay and its limits are described in the [research-model regression](PHASE28_RESEARCH_MODEL_REGRESSION.md).
