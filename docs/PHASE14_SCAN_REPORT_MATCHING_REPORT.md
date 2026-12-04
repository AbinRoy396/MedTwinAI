# Phase 14 scan–report matching

Migration 011 adds append-only association reviews keyed by patient, radiology document and revision. A composite foreign key scopes the DICOM study to the same patient. The existing Phase 13 ledger provides the report candidate IDs. Phase 12 remains responsible for storage, study grouping, duplicate SOP handling and file identity holds.

The isolated service compares explicit study and series UIDs, modality, body part and dates, and reports the comparison for each field. It returns exact, possible, conflicting or unmatched associations. Study inventory in Phase 15 identifies scans without a current confirmation. Missing identifiers cannot manufacture an exact association. An ambiguous date is a conflict. A reviewer can record an association-specific date correction with a reason. The original comparison, correction, evidence references and decision remain available. Confirmation of an unresolved conflict is blocked. No DICOM metadata is overwritten. A confirmed association concerns source metadata and is not evidence of agreement between an image and a diagnosis.

The route requires an assigned clinician and allowed origin. The review transaction verifies version and scope, stores evidence and audit together and supports UUID replay. History uses an ascending revision cursor. The matcher supports the existing DICOM profile across modalities. Individual ECG signal files and scan exports without DICOM study identifiers lack an automatic study link. Time-of-day matching, accession/issuer mapping and richer metadata corrections still require validated contracts.

Focused PostgreSQL verification with Phase 13 produced 12 passed, 0 failed, 0 skipped, and 2 warnings. Tests include multiple series, mismatched dates, explicit correction, unchanged DICOM metadata, stale revision, replay and cross-patient denial.

[Frontend contract](FRONTEND_API_HANDOFF.md) · [Migration 011](../backend/migrations/011_scan_report_reviews.sql)
