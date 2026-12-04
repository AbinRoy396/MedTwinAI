# Phase 28 feature availability

| Surface | Phase 28 status | Conditions and limitation |
| --- | --- | --- |
| Default authenticated workspace | Available in the tested local profile | 77 OpenAPI paths / 83 operations; secure session-cookie scheme documented. |
| Patient and Digital Twin APIs | Existing contract; regression passed | Authenticated PostgreSQL tests used synthetic patients only. |
| PDF/document workflow | Opt-in isolated profile | Requires authenticated PostgreSQL, non-root POSIX, synthetic-scope setting, private storage, and configured role connections. |
| DICOM and medical-file ingestion | Opt-in isolated profile | Explicit modality/category validation; metadata ingestion is not image interpretation. |
| Research catalogue | Opt-in local profile | Requires authenticated workspace and local-loopback request validation. |
| Research inference | Disabled by default; research-only when explicitly enabled | Requires trusted local artifacts; subprocess is bounded and CPU inference; not clinical production inference. |
| OCR | Local Tesseract verified | Synthetic-only; findings remain unreviewed until clinician correction/review and explicit publication. |
| Clinical production model inference | Disabled | No clinical activation gate was changed. |
| Frontend workflow screens | Not implemented in this phase | Frontend source is owned by another developer and was not modified. |

The current default profile is represented by the generated external OpenAPI snapshot. A source module or test-only
router is not evidence that an endpoint is mounted in a running application.
