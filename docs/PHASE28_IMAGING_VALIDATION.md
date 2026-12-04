# Phase 28 imaging validation

## Current DICOM contract

The parser extracts DICOM modality from `(0008,0060)`. The ingestion service validates that value against the
submitted category before associating or persisting the file. Supported mappings are explicit:

| Category | Accepted DICOM modality |
| --- | --- |
| `chest_xray` | `CR`, `DX`, `RG` |
| `echocardiography`, `kidney_ultrasound`, `liver_ultrasound` | `US` |
| `kidney_ct`, `liver_ct` | `CT` |
| `cardiac_ct_mri` | `CT`, `MR` |
| `other_imaging` | Any modality in the parser's supported DICOM modality allowlist |

Missing modality, unsupported modality, unknown category, and category/modality mismatch fail closed with stable
errors. A mismatch returns HTTP 422 (`modality_category_mismatch`). CT is not a chest X-ray; callers should use an
appropriate CT category or `other_imaging`. Modality, anatomical category, study association, task, and clinician
interpretation remain separate concepts.

## Phase 28 change and tests

The implementation was already enforcing this contract. Phase 28 repaired stale synthetic fixtures and extended
coverage for valid DX chest radiography, valid CT under `other_imaging`, incompatible CT-as-chest-X-ray, missing
or unsupported modality, unknown categories, batch atomicity, and historical mismatches. Association proposals
exclude an incompatible historical row and do not rewrite its stored category or modality.

Focused DICOM, association, integrated workflow, and grants tests passed 25/25. The final backend regression passed
456 tests with 0 failures and 23 skips. No real scan was used and no image pixels were interpreted. No production
inference gate or frontend code changed.

The Phase 27 report's accepted CT-as-`chest_xray` fixture describes historical behavior and is superseded by this
current validation contract; it remains a historical record rather than a current promise.
