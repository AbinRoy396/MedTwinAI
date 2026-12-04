# Phase 27 document workflow

An image-only synthetic laboratory PDF uploaded as `kind=lab_report` and a file part (202). Exact upload retry returned the same document ID. Explicit queue (202) and run (200) returned `review_required`. Candidate listing (200) showed an OCR-unverified observation. Clinician correction changed 88 to 89 mg/dL, with a separate reviewer, source anchors and retained original extraction. A stale review returned 409. An explicit publication call returned a receipt (200), and retry left one committed observation for that reviewed candidate. Date precision remained day-level. The clinical activation flags remained unset.

The browser exercised the endpoints with credentialed Fetch and real CORS from the Next.js origin. The current UI lacks the upload, extraction and review screens.

