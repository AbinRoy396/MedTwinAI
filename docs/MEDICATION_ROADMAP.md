# MedTwinAI medication safety workstream

The [v1.0 implementation and verification ledger](MEDICATION_V1.md) supersedes the phase estimates below. Priorities remaining are independent review, Indian labeling rights and applicability, licensed interaction coverage and deployment hardening.

This is the historical pre-implementation audit. See [the implementation report](SAFETY_VERIFICATION.md) and [current demo](RENAL_DEMO.md) for changes since the baseline.

Baseline 14 December 2026, origin HEAD be86efc, local research edits present. Phase numbers below belong to this workstream. Use synthetic records only. No medical device approval, clinical validation, physiological simulation, diagnosis, prescribing or automatic therapy changes.

## Source audit before implementation

|Feature|Status|Evidence and boundary|
|---|---|---|
|CKD|Implemented and tested|ai/diseases/chronic_kidney_disease.py, wrapper smoke test|
|Diabetes|Implemented and tested|ai/diseases/diabetes.py, wrapper smoke test|
|Heart disease|Implemented and tested|ai/diseases/heart_disease.py, explanation API test|
|Liver disease|Implemented and tested|ai/diseases/liver_disease.py, wrapper smoke test|
|Pneumonia|Implemented and tested|ai/diseases/pneumonia.py, image route stores a pixel digest|
|Sepsis status|Partially implemented|research_routes.py has separate research handling. Public /predict/sepsis is synthetic|
|Stroke status|Partially implemented|research_routes.py references stroke_status_research_v1. /predict/stroke-risk is synthetic|
|Digital twin|Partially implemented|ai/digital_twin/models.py and backend/app/longitudinal_state.py coexist. Legacy records can lack time offsets or course linkage|
|Patient timeline|Implemented and tested|test_api.py checks prediction history. longitudinal_trends.py has separate tests|
|FastAPI|Implemented and tested|backend/app/main.py mounts workspace, patient access and research routers|
|PostgreSQL|Partially implemented|database.py, postgres_store.py, migrations 001–012. New normalized safety records absent. Live DB unverified|
|Explainability|Partially implemented|ai/tabular/explainability.py and prediction explanations. Attribution coverage across models unverified|
|Clinician review|Partially implemented|prediction acceptance tested. Separate medication alert disposition and re-review needed|
|Medication rules|Partially implemented|catalog 1.2.0, combination ingredients, reconciliation, allergy and interaction logic. Incomplete provenance, disabled rules and no comprehensive temporal ADR assessment|
|Next.js|Partially implemented|frontend/app/page.tsx composes medication-check.tsx, measurement-history.tsx and patient-activity.tsx. Dedicated evidence and alert review still needed|

Tested means software behavior only. ai/models/registry.json marks the first five candidates unvalidated. Do not infer future events from status or attach a calibration claim to confidence. Preserve dataset, evaluation split, external validation status, version, inputs, missingness, attribution limitations and time independently.

Release blockers include legacy /drugs/dosage/adjust (falls back to the first indication), /drugs/safety/comprehensive (calls it), and /drugs/conditions/{condition}/recommendations. Keep these outside the workflow. Audit integrated routes and retire unsafe output with client migration before deployment. No guarantee that an absent warning means safety.

## Architecture and contracts

Next.js session → FastAPI workspace authorization and audit → patient_access grant or assignment → immutable evidence snapshot → separate model, reconciliation and deterministic rule services → pending findings → clinician disposition → patient-visible report. Recheck grants and snapshot version at commit. Use the existing cookie, origin checks and audit action templates. Never log bodies, identifiers in free text or lab values.

Use existing unprefixed routes. GET /medications/scope returns boundaries. GET /medications/search?q= and /medications/{drug_id}/references return product-specific metadata and evidence. Reuse /patients/{patient_id}/medication-history. Proposed GET /patients/{patient_id}/organ-trends and /safety-alerts return dated series and findings. Proposed POST /patients/{patient_id}/medications/{operation} supports check-interactions, check-allergies, check-contraindications, analyze-side-effects and analyze-patient with snapshot ID and as-of instant. Derive inputs server-side. POST /patients/{patient_id}/medications/clinician-review accepts alert ID, expected revision, decision, reason and idempotency key. Actor comes from session. Reject stale writes with 409, invalid inputs with 422, unauthenticated with 401 and unauthorized with 403 or concealed 404.

Reuse medtwin_users, medtwin_patients, medtwin_predictions, medtwin_access_audit and medtwin_clinical_lab_events with provenance. Proposed medtwin_ tables below use primary keys, patient and author FKs, patient/time indexes and unique source event IDs. Add patient_conditions, patient_allergies, patient_observations, patient_symptoms and patient_medications (product FK, dose, unit, schedule and checked intervals). Require observation time, unit, source and quality. Preserve conflicts. Map lab results to existing events. Add medications, medication_ingredients, medication_references (unique product, jurisdiction, version, section), clinical_rule_versions, drug_interaction_rules (ordered unique pairs), adverse_effect_references, medication_safety_alerts and append-only clinician_reviews with composite patient/alert FK and unique revision. Use a separate migration role, restrict runtime writes and test cross-patient isolation. Reconcile legacy JSON before switching reads.

Resolve exact product and ingredients first. Unknown names, stale, future, malformed, conflicting or incomplete evidence block dependent conclusions. Compare active courses for ingredient and reviewed class overlap. Match allergies, conditions and sourced pairs separately. Findings carry drugs, trigger facts, category, source version, significance if supplied, explanation, missing inputs, review action and pending status. Compare symptom onset with exposure and alternative conditions or drugs. Distinguish documented effect, possible association, alternative explanation, insufficient evidence and sourced urgent assessment. No causal inference or numerical ADR risk.

## Checklist and proposed files

Each row requires its own test gate before promotion. Paths under app and tests are relative to backend unless specified.

|Days|Objective and files|Gate|
|---|---|---|
|1–4|Scope, app/medication_reference.py, app/main.py, app/workspace.py, tests/test_medication_reference.py|Role matrix and immutable restrictions|
|5–9|Curate one reference in app/medication_reference.py and extend same tests|Version, jurisdiction, exact lookup, unsupported cases|
|10–14|backend/migrations/013_medication_evidence.sql, tests/test_medication_schema_postgres.py|Apply twice through migrate, FK, role and isolation probes|
|15–20|tests/fixtures/renal_review.json, tests/test_renal_fixture.py|Synthetic provenance, bad units and conflicts|
|21–27|app/disease_risk_readiness.py, tests/test_disease_risk_readiness.py|Seven distinct task and validation labels|
|28–34|app/medication_evidence.py, tests/test_medication_reconciliation.py|Time zones, unknown dates, conflicting courses|
|35–40|app/medication_catalog.py, tests/test_medication_catalog.py|Aliases, brands, combination and ambiguous products|
|41–46|app/reconciled_medication_safety.py, tests/test_reconciled_medication_safety.py|Duplicate, allergy, contraindication and interaction controls|
|47–53|app/adverse_events.py, tests/test_adverse_events.py|Onset before and after exposure, alternatives, unknowns|
|54–60|app/organ_review.py, tests/test_organ_review.py|eGFR, creatinine, UACR, electrolytes, hepatic labs and BP series|
|61–67|app/treatment_option_comparison.py, app/main.py, tests/test_treatment_option_comparison.py|Indication and source gates, retire dose calculations|
|68–72|app/alert_reviews.py, tests/test_alert_reviews_postgres.py|Audit attribution, concurrent review, grant revocation|
|73–79|frontend/app/page.tsx, measurement-history.tsx and patient-activity.tsx (Anupama), medication-check.tsx and new alert-review.tsx (Sandhra) in frontend/app|Shared role and accessibility walkthrough|
|80–85|frontend/tests/renal-review.spec.ts, scripts/evaluate_renal_review.py|Independent adjudication, TP/FP/FN, precision, sensitivity, coverage, p50/p95 latency, usability task failures|
|86–88|README.md, docker-compose.yml|Clean install, least privilege, backup restore, no secrets|
|89–90|docs/RENAL_DEMO.md|Replay and document limitations|

Abin owns model, API, safety logic and backend tests. Anupama owns data provenance and schema. Sandhra coordinates research, integration tests and documentation. Assignments describe planned work only.

## Evidence dependencies

The first offline record summarizes [DailyMed set ed6e6f87-ddd7-4c9d-a263-47154d3a9478](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ed6e6f87-ddd7-4c9d-a263-47154d3a9478), version 103 published 3 December 2026, accessed 14 December 2026. Check the version history because the landing page can change. Sections 2.4 and 6.1 support the renal and selected adverse effect summaries. This is a manually transcribed research sample pending independent review. It does not supply executable rules.

### Reproduce phases 1 and 2

From the repository root in PowerShell with the backend dependencies installed, run

```powershell
py -3.12 -m pytest -q backend/tests/test_medication_reference.py backend/tests/test_clinical_api_contracts.py -rs
```

The local Python 3.10 environment fails on StrEnum. The role matrix uses a stub session resolver and audit sink with the real authorization dependency and middleware. For a live smoke test follow the [README](../README.md) Compose setup with auth enabled, rebuild the backend and provision a synthetic reviewer if needed.

```powershell
docker compose exec backend python -m app.create_account demo-reviewer clinician_reviewer
```

Sign in through the dashboard as that reviewer. In the same browser visit http://localhost:8000/medications/scope and http://localhost:8000/medications/search?q=metformin then open http://localhost:8000/medications/ed6e6f87-ddd7-4c9d-a263-47154d3a9478/references. Check the US scope and version. Use medication names only in search because infrastructure may log URLs. Unknown names return an empty list, invalid IDs return 422 and absent products return 404. Signed-out requests and local auth bypass return 401. A patient account receives 403. These routes read no chart data, require no new migration and never call a third party.

### Ingestion gates

- [RxNav](https://lhncbc.nlm.nih.gov/RxNav/APIs/index.html) for US terminology. Check terms, release identifier and UMLS restrictions for proprietary vocabulary. Require a separately licensed or curated interaction source.
- [DailyMed](https://dailymed.nlm.nih.gov/dailymed/app-support-web-services.cfm) for US SPL metadata. Pin set ID and version, monitor label changes and require human re-review. [openFDA](https://open.fda.gov/apis/drug/label/) is a secondary lookup candidate.
- [KDIGO](https://kdigo.org/guidelines/ckd-evaluation-and-management/) for guideline review. Verify edition, permissions and local national prescribing references before exposing treatment categories. US evidence cannot establish Indian approval.
- No live ingestion until endpoint availability, update cadence, redistribution rights, local applicability and independent review are recorded per source. Use synthetic fixtures for gaps. Keep patient data offline.

Demo acceptance case: synthetic type 2 diabetes, reconciled metformin exposure and declining serial eGFR. Show dates and units, missing albuminuria and other inputs, distinguish renal precautions from causation, require indication, contraindication, concurrent therapy and monitoring review before showing applicable sourced categories. Repeat with conflicting results and revoked access. No automatic treatment decision.
