# Phase 27 connected Chromium run

Playwright 1.65.1 used Chromium 159.0.8154.6 with certificate checking enabled. The unchanged Next.js workspace rendered sign-in, the clinician patient list, patient selection, the researcher workspace and sign-out. Actions without a UI used Fetch from the same running browser page, with the actual cookie and CORS. PostgreSQL 16.13, the document store and the OCR worker were real isolated services.

| Connected step | Verification |
| --- | --- |
| Administrator login, create, edit, and assign | UI login; browser API calls 201, 200 and 200 |
| Clinician login, refresh and select | Existing UI, session persisted and correct patient scoped |
| Upload image-only PDF, queue OCR, review and publish | Browser API calls; correction 88 → 89 mg/dL; one durable receipt |
| DICOM and accepted radiology statement, scan association | Browser API calls, explicit confirmation and provenance |
| Manual historical medication, longitudinal view, clinician report | Browser API calls; medication reconciled as historical without course ID; corrected lab and imaging metadata present |
| Logout, cross-patient and researcher boundaries | UI sign-out and real browser API denials |
| Catalogue and disabled research scoring | Researcher UI login; browser API seven entries and gated scoring |

Evidence in the local test folder `D:/MedTwinAI-phase27`: `browser-verified.log`, `browser-negative.log`, `clinician.png`, `researcher.png`, `api-evidence.json`, `catalog.json` and `openapi.json`. Screenshots show existing UI only. The current Next.js pages cannot complete the entire sequence through UI controls.

To reproduce, configure the loopback profile in the [TLS report](PHASE27_LOOPBACK_TLS.md), seed a disposable migrated schema with one administrator, two clinicians and a researcher, and apply `app.clinical_grants` to separate runtime roles. Use synthetic image-only PDF input built with `scripts/phase19_ocr.py`, DICOM with `backend/tests/test_phase12_medical_files.py`, and radiology PDF with `backend/tests/test_document_processing.py`. Seed a new disposable schema or generate new unique imaging identifiers on a rerun. Follow the [API handoff](PHASE27_FRONTEND_INTEGRATION_HANDOFF.md) with a Playwright `page.evaluate(fetch(...))` for currently unimplemented UI steps. Keep browser TLS checking enabled and collect screenshots only on authenticated workspace views. Browser and setup harnesses from this run are in the local test folder.
