# Phase 23 local OCR verification

## Environment and protocol

OCR ran locally in the non-root WSL Python 3.12.10 environment with Pillow 12.2.0, pypdf 7.2.0, tesserocr and Tesseract 5.5.1. The application validation path and isolated OCR worker were used. No network OCR service, real patient data, or downloaded document was used.

The reproducible synthetic-only harness is [phase23_ocr.py](../scripts/phase23_ocr.py). It creates clean, EXIF-rotated, low-contrast, skewed and phone-photo-style JPEGs; single-page and two-page scanned PDFs; a blank negative control; and a synthetic prescription. Ground truth exists only in the harness.

## Measured results

- **9 documents**, **10 pages**, 8 text-bearing documents.
- Whitespace-normalized OCR text: **0 character edits / 546 reference characters** (CER 0.000) and **0 word edits / 77 reference words** (WER 0.000).
- Laboratory fields: **15 exact / 15 emitted**, precision 1.000, recall 1.000. Exactness requires matching name, value, unit and date, including expected unknowns.
- Unit correctness: **15/15** for fields whose names were extracted. The synthetic sodium value without a unit remained unit-unknown.
- Date correctness: **15/15** for extracted field names. The sodium field without a date remained date-unknown.
- Unknown synthetic `Ferritin` was preserved without a mapped code.
- Synthetic prescription: **1/1** medication candidates matched the expected name, ingredient, dose, route and frequency; its effective date remained null. Candidate remained unverified.
- Blank negative control returned `unsupported_scan` with no candidate. This is an intentional rejection, not a missed text-bearing case.
- All recognized documents remained `review_required`; no OCR finding was auto-published.

These are small, synthetic fixture results and not estimates of clinical-document accuracy. The report does not imply robustness to arbitrary handwriting, languages, layout, scanner artifacts, or medical populations.

## Correction and publication

The opt-in PostgreSQL live test passed. It required explicit correction before publication of an OCR glucose candidate, preserved the Twin, and verified a prescription-derived medication candidate could not be published into active medication state. See [backend stability](PHASE23_BACKEND_STABILITY.md) and [end-to-end validation](PHASE23_END_TO_END_VALIDATION.md).
