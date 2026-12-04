# Phase 27 imaging association

The browser posted the existing synthetic chest CT DICOM fixture (201), then uploaded and extracted a separate synthetic radiology report. The matching proposal used study UID `2.25.1`. Explicit confirmation with `expected_revision:0` and an idempotency key returned 201. Longitudinal evidence preserved modality `CT` and labeled the result `clinician_confirmed_metadata`. This verifies metadata linkage. Pixel interpretation or diagnostic model inference was outside this workflow.

The existing upload fixture submits `category=chest_xray` even though the DICOM metadata says `CT`. The service accepts this category as caller-supplied classification and retains technical modality independently. This is a confirmed label mismatch. Use `other_imaging` for chest CT until a typed category/modality contract is approved, and display parsed modality separately from upload category. Strict category-to-modality enforcement requires a migration policy for existing mismatches and updated integration fixtures.

