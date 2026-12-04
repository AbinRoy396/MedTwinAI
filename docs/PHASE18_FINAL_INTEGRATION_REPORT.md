# Phase 18 isolated backend integration

## Reproducible workflow

Use synthetic patient records and files with an isolated PostgreSQL 16 database on loopback. Set MEDTWIN_DOCUMENT_TEST_DATABASE_URL to the disposable test database URL. Tests create and tear down temporary schemas. The normal application retains its existing gates. The test harness explicitly mounts the scoped document, scan association, research heart and evidence-view routers.

```
python -m pytest backend/tests/test_phase13_extraction.py backend/tests/test_phase14_association.py backend/tests/test_phase18_master_workflow.py -q
python -m pytest backend/tests ai/digital_twin -q -rs
```

For a college presentation, run the isolated workflow first. Show the manual correction chain, corrected PDF publication and provenance, DICOM association, descriptive Twin view, separately labeled heart benchmark response, and the clinician report with medication and model gaps. The test builds the synthetic Twin and manual entries on the same helpers as the backend. The separate authenticated workspace run exercises the actual patient management and manual entry HTTP routes. A live phone-to-chart OCR demo requires a verified OCR runtime and browser integration.

## Verification results

| Suite | Passed | Failed | Skipped | Warnings |
| --- | ---: | ---: | ---: | ---: |
| Full backend and Digital Twin with PostgreSQL 16 | 421 | 0 | 14 | 39 |
| Authenticated PostgreSQL workspace | 7 | 0 | 0 | 23 |
| Non-root WSL PostgreSQL and real POSIX private storage | 41 | 0 | 0 | 13 |

Separate runs cover 13 Windows skips. Optional Torch remains skipped. The combined verification exercises source-scoped authorization, linked report extraction, correction and publication, cross-patient denial, active and historical evidence views, no stored Twin changes from reads, and a real manifest-approved heart inference using synthetic values. Previous Phase 13 tests cover OCR adapter behavior plus a real sandbox missing-dependency result. No frontend source, clinical thresholds, medication rules, or trained release artifacts changed.

## Readiness and limits

This is an academic research prototype. It can demonstrate the isolated synthetic backend workflow and measured retrospective benchmarks. It cannot yet demonstrate clinical deployment, verified OCR recognition, clinical-grade imaging or clinical model validation. Intended deployment verification still requires encrypted and coordinated database/storage restoration, approved retention and key handling, runtime resource and permission checks, and independent dataset/model validation. No source data, credentials or private files belong in a presentation.

[Frontend handoff](FRONTEND_API_HANDOFF.md) · [Research benchmarks](PHASE16_AI_TRAINING_EVALUATION_REPORT.md) · [Combined integration test](../backend/tests/test_phase18_master_workflow.py)

### Database restore check

A fresh PostgreSQL 16.13 instance was migrated and seeded with one synthetic patient. After a clean shutdown its data directory was copied, then started independently on a different loopback port. The restored copy returned the synthetic patient, all 11 migration ledger entries and the association table. Both instances were stopped. This verifies a cold physical copy for this version and host. The bundle did not include `pg_dump` or `pg_restore`, so logical restore, production grants, and paired encrypted file-volume restoration remain unverified.
