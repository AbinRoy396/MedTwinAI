# Phase 28 OCR verification

## Runtime and execution

The local executable was `/usr/bin/tesseract`, version 4.1.1 (Leptonica 1.82.0). No external OCR service was used.
The Phase 28 OCR integration used only generated synthetic report content and a synthetic scanned PDF.

`backend/tests/test_phase26_workflows.py::test_composed_workflow_real_ocr_correction_and_publication` passed:
1 passed, 10 deselected, 3 warnings in 6.06 seconds. It exercised upload, local extraction, an explicit clinician
correction, publication, longitudinal evidence retrieval, and session teardown. The review gate prevented direct
publication of an unreviewed OCR candidate.

## Accuracy boundary

Phase 28 did not recompute corpus-wide character/word accuracy or laboratory-field precision/recall. The most recent
measured accuracy remains the historical Phase 23 synthetic run: 9 documents / 10 pages, CER 0 and WER 0 on 546
characters / 77 words, with 15/15 expected laboratory fields exact. That is not a Phase 28 measurement and does not
establish accuracy on real reports, handwriting, or other scanners.

Unknown names, missing units/dates, rotation, low-quality images, and medication/course behavior remain governed by
the prior synthetic OCR verification reports and explicit clinician review. No extracted medication is activated
automatically. See [Phase 27 document workflow](PHASE27_DOCUMENT_WORKFLOW.md) for the connected synthetic flow.
