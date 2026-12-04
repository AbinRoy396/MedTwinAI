# Phase 28 API contract audit

The authenticated default-app schema was generated from the current `app.main` application with local document
workflow and research-catalogue flags disabled. It contains 77 paths and 83 operations and includes
`WorkspaceSessionCookie` for protected operations. The 261,556-byte snapshot is outside Git at
`D:\MedTwinAI-phase28\metrics\phase28_openapi_default.json`. Its SHA-256 is
`601F34F185A23EB7301D9112D338AC3615F04FC0033EF58076E2716B7711F9B5`.

No request/response model or public route was added in Phase 28. The DICOM validation contract is enforced in the
service and tested with stable error codes:

- `missing_dicom_modality`: HTTP 422.
- `unsupported_dicom_modality`: HTTP 422.
- `modality_category_mismatch`: HTTP 422.
- Unknown category and malformed inputs are rejected; batch failure does not partially persist files.

The local research/document route profile is opt-in and should be treated as unavailable unless its runtime checks
and feature configuration have been satisfied. The default OpenAPI snapshot does not contain those optional paths.
Do not generate frontend types from test-only builders or infer enabled status from source.
