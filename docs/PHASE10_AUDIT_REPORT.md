# Phase 10 readiness audit

Audited main at HEAD 0f7a5efa with local Phase 9 work, including migrations 006–008 and the unmounted clinical
transport. Live authenticated OpenAPI had 60 path keys and no /v2 paths. This audit changed documentation only.
Clinical publication and automation remained disabled in the live application.

| Component | Existing implementation | Status | Evidence | Smallest missing work | Priority |
| --- | --- | --- | --- | --- | --- |
| Authentication and authorization | Local cookie workspace, role and assignment checks, purpose-specific research view, audit and PostgreSQL lock capabilities | Complete for local synthetic use | [workspace](../backend/app/workspace.py), [role verification](phase-9b-database-security.md), browser and PG tests | Target TLS, secrets and grant verification | High |
| Patient and manual entry | Create/list/detail, EHR import, vitals/events, consultations and patient reports | Partial | [routes](../backend/app/main.py) | Existing generic vitals and event writes are not clinician allowlist entries. Add scoped manual observation provenance, bounded units/dates and correction contract before any activation. Define demographic correction/archive behavior. | P0 |
| PostgreSQL | Versioned 001–008, scoped review, immutable lab publication and receipt provenance | Complete in disposable PG | [migrations](phase-9a-postgresql-migrations.md) and migration/role regression | Target approval, backup/restore and encrypted storage | High |
| PDF flow | Private storage, scope/integrity, retries, deduplication, revisioned review and lab publication | Complete in isolated pilot | [document API](../backend/app/document_routes.py), [publication](../backend/app/clinical_publication_postgres.py) | Safe approved mount, target recovery and frontend review | High |
| OCR and extraction | Native PDF text, candidate rules, optional bounded embedded-image OCR | Partial | [parser worker](../ai/ehr/_document_worker.py) | Qualify sandboxed tesserocr, native runtime and languages. Annotate synthetic fixtures and measure field, unit and review error coverage. | High |
| Photo/scan ingestion | In-memory bounded PNG/JPEG legacy CXR decoder, persistent upload accepts PDF only | Missing | [CXR route](../backend/app/main.py), [PDF processor](../ai/ehr/document_processing.py) | Private upload and safe decoder for image/study formats. Add explicit modality, scoped identifiers and de-identification policy. | High |
| Scan–report association | Source document/candidate/review linkage for published labs | Missing | No scoped scan/study association service found | Review explicit same-patient metadata links, reject conflicts and distinguish linkage from diagnostic interpretation. | High |
| Longitudinal Twin | Legacy Twin plus correction-aware verified history, reconstruction and descriptive trends | Partial | [state](../backend/app/longitudinal_state.py), [trends](../backend/app/longitudinal_trends.py) | Approved read bridge and explicit acquisition context. Avoid rewriting the stored Twin. | High |
| Seven models | Verified artifacts, synthetic execution, offline evaluation and clinical readiness statuses | Blocked clinically | [model matrix](MODEL_EVALUATION_MATRIX.md) | Fix heart contract explicitly, audit cohort leakage and validate externally. | P0 before use |
| Medication safety | Existing rules and scoped evidence checks, reconciliation and comparison | Partial | [4B](medication-safety-integration-phase-4b.md), [6B](treatment-option-comparison-phase-6b.md) | Durable medication courses and authoritative allergy, condition and renal evidence. Missing, excluded and conflicting context must remain visible. | High |
| Clinical report | Legacy summary and exports, optional text summarizer, internal evidence/option DTOs | Partial | [API contracts](../backend/app/clinical_api_contracts.py) | Evidence-only composed report with provenance and limitations. Keep legacy benchmark scores and hypothetical options separate. | High |
| Frontend | Existing workspace login, patient selection, legacy Twin and medication UI | Partial | Browser login smoke and source inspection | No committed history, document review, evidence or comparison integration. Teammate-owned. | High |
| Target infrastructure | Docker/Compose definitions and preflight | Requires verification | [preflight](../backend/app/deployment_readiness.py), Docker unavailable | Verify actual mounts/identity, encrypted storage, secrets, safe worker recovery and TLS. | High |

## Four-organ imaging

| Organ | Upload, study metadata and report association | AI interpretation |
| --- | --- | --- |
| Lung | Legacy PNG/JPEG byte input. No private image/study persistence, DICOM series parser or verified scan–report link. Generic PDF and optional text routes are separate. | PneumoniaMNIST executes at 28×28. Optional CXR DenseNet file integrity verified, execution blocked by missing Torch. No CT model. |
| Heart | Existing 12-lead ECG array contract. No echo, cardiac CT/MRI study handling or verified scan–report association. | Optional ECG checkpoint verifies bytes, execution blocked. No echo, CCTA or CMR interpretation. |
| Kidney | Generic report review, no kidney ultrasound/CT/MRI upload, study metadata or association. | No imaging model. CKD tabular classifications do not establish scan findings. |
| Liver | Generic report review, no liver ultrasound/CT/MRI upload, study metadata or association. | No imaging model. ILPD classification is separate. |

All three optional ECG/CXR/fusion manifest hashes matched. Bytes alone establish neither execution nor weight
provenance. ECG and CXR legacy training uses row splits. Fusion training samples separate cohorts and concatenates
arrays by position, with no verified patient pairing. It cannot provide multimodal clinical evidence.
The optional text summarizer can request pretrained weights during initialization. Its output has no clinician
verification and cannot become a chart fact. Qualify offline artifacts and separately test summarization and actual
image inference. [ECG](../ai/imaging/ecg/ecg_model.py) · [CXR](../ai/imaging/chest_xray/chest_xray_model.py) ·
[Fusion script](../ai/train_multimodal.py) · [Report summarizer](../ai/imaging/reports/report_summarizer.py).

## Contract findings

- The clinical readiness path blocks all seven models. Legacy authenticated research endpoints remain mounted and may
  persist predictions. Heart requires 13 public inputs but selects the seven fitted fields in the handler. Preserve
  current compatibility while reviewing a versioned contract. Keep research output separate from verified evidence.
- Legacy unified prediction can substitute default patient-like tabular values and reports assigned-class confidence
  as risk. The no-image branch can receive fields incompatible with the heart estimator. Exclude this interface from
  the clinician report. Replace only under a separately reviewed research protocol with explicit acquisition inputs.
- Existing OCR handles a limited embedded-image PDF shape. Tiny-fixture sandbox success does not establish OCR quality.
  Raw images, structured study metadata, association and diagnostic interpretation are separate milestones.

## Executed verification

| Run | Environment | Result |
| --- | --- | --- |
| python -m pytest backend/tests digital_twin/tests -q -rs --tb=short --disable-warnings | Windows Python 3.12, disposable PostgreSQL 16.13 | 392 passed, 0 failed, 10 skipped, 39 warnings, 119.80 s |
| app.migrate then pytest backend/tests/test_workspace.py -q --disable-warnings | Fresh authenticated loopback PostgreSQL, Windows Python 3.12 | 3 passed, 0 failed/skipped, 23 warnings, 7.19 s tests |
| pytest pilot, document deployment, roles and runtime hardening with Linux opt-in | Non-root WSL Python 3.13, loopback PG16 and Bubblewrap | 10 passed, 0 failed/skipped, 6 warnings, 29.82 s. Twelve patients, 13 PDFs and receipts, one correction. Timed loop 18.124 s |
| python -m pytest ai/test_imaging.py --collect-only -q --tb=short | Windows Python 3.12 | One collection error, Torch unavailable, zero tests collected |
| Stored metric and manifest probes | Windows Python 3.12 | Seven disease hashes and three optional imaging/fusion hashes matched. No new labeled evaluation |
| Playwright Edge smoke | Frontend 3001, backend 8001, fresh authenticated local workspace | Landing page, login and authenticated session HTTP 200. No clinical browser workflow was exercised |

Nine Windows skips passed separately in WSL or the authenticated workspace. The Torch collection problem is
environmental and occurred without Phase 10 code changes. The backend suite included technical estimator execution
with synthetic inputs. Optional imaging inference, OCR quality, Docker, target deployment and independent clinical
accuracy remain unverified. Focused tests overlap the full regression. No datasets or weights were downloaded.
Start with the [Phase 11 manual entry contract](PHASE11_TO_18_IMPLEMENTATION_PLAN.md).
