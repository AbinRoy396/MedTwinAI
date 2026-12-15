# Safety workstream implementation report

See the [v1.1 academic release report](V11_VERIFICATION.md) for the ten-product catalog, verified workflows, screenshots and remaining limits. Earlier counts describe historical versions.

**Current results** · [Medication Safety v1.0](MEDICATION_V1.md) includes live PostgreSQL, FastAPI and Next.js verification and the expanded catalog. The report below is the historical Phase 16 baseline, including the earlier in-process browser method.

14 December 2026 · local branch research/publication-upgrade · starting commit be86efc. Existing research changes were present and were preserved. Results below cover the working tree. Baseline reproduction on Python 3.12 yielded 132 passes, four skips and zero failures. All counts refer to individual runs and overlap.

[Setup, architecture, ER diagram, sources and API contracts](RENAL_DEMO.md) · [original source audit and estimates](MEDICATION_ROADMAP.md)

## Phase ledger

Each row records the implementation increment, checks and limitations. Test counts shown as passed / failed / skipped. No migrations beyond 013 were added. No new API contracts beyond the routes identified below were needed. Subsequent rows describe the next implementation step. Pending independent review applies to every evidence feature.

|Phase and status|Files created (+) or modified (~)|Implementation, verification and limits|
|---|---|---|
|2 · Reference · partial|~ backend/app/medication_reference.py, + backend/tests/test_safety.py|Extended the existing scope/search/reference contracts with one versioned US label. 25/0/0 including backend/tests/test_medication_reference.py. Label version checked against DailyMed. India-specific applicability and reuse rights remain unresolved.|
|3 · PostgreSQL · implemented for demo|+ backend/migrations/013_medication_evidence.sql, + backend/tests/test_safety_postgres.py, ~ backend/app/clinical_grants.py|Reused patients, users, audit and predictions. Added normalized synthetic observations, courses, symptoms, source and review records. 6/0/0 including migration replay and constraints on PostgreSQL 16.13. Database role testing does not constitute deployment approval.|
|4 · Synthetic data · implemented|+ backend/app/safety_chart.py, + backend/app/safety_fixtures.py, ~ backend/tests/test_safety.py|13 named scenarios. Reject invalid units, future dates and malformed values. 18/0/0. No new clinical dataset or benchmark download.|
|5 · Models · partial|~ backend/app/main.py, ~ backend/tests/test_api.py|Existing disease wrappers preserved. Added version and scope to public sepsis and stroke demo responses. 32/0/0 including backend/tests/test_disease_models.py. The prediction store and seven wrappers existed already. No retraining, external validation or cross-model calibration.|
|6 · Chart · implemented for synthetic projection|+ backend/app/safety_store.py, ~ backend/tests/test_safety_postgres.py|Patient-scoped SQL round trip, reference integrity check, course linkage and ordered observations. 7/0/0 with migration tests. Report routes delivered in phase 12. Legacy medication JSON and published clinical laboratory streams remain separate.|
|7 · Identity · partial|+ backend/app/safety_rules.py, ~ backend/tests/test_safety.py|Exact normalized names, product strength, route and formulation checks. 19/0/0. Unverified brands, combination products, spelling approximations and other formulations stay unresolved.|
|8 · Medication checks · partial|~ backend/app/safety_rules.py, ~ backend/tests/test_safety.py|Metformin and topiramate interaction, ingredient allergy, metabolic acidosis, hepatic precaution, overlap and conflicts. 26/0/0. No comprehensive interaction or therapeutic class database.|
|9 · Adverse effects · partial|~ backend/app/safety_rules.py, ~ backend/tests/test_safety.py|Selected effects and warning signs, temporal ordering, alternate chronology and missing dates. 31/0/0. Symptoms are exact terms and exposure comparisons use calendar days. No causal attribution, numeric risk or differential diagnosis.|
|10 · Organ monitoring · partial|~ backend/app/safety_rules.py, ~ backend/tests/test_safety.py|36/0/0 with eGFR boundaries, stale and conflicting observations. 37/0/0 after adding an acute cardiovascular context check. Trends are descriptive. The 90-day cutoff is a demo convention. No threshold-based liver injury, hypertension or electrolyte diagnoses.|
|11 · Label review and retirement · partial|~ backend/app/main.py, ~ ai/medication/medication_module.py, ~ backend/tests/test_medication_module.py, ~ backend/tests/test_api.py|Removed individualized dose logic and therapy suggestions. 410 for authorized requests to both retired routes. Removed dosing from detail, lookup, comprehensive and combined disease checks. Updated tests that previously demanded dose advice. 49/0/0 in medication, API and integrity regression run. Dose sections are source links only. Two educational category summaries appear in phase 12. Uncurated legacy routes remain outside the synthetic workflow.|
|12 · Review · implemented for demo|+ backend/app/safety_review.py, + backend/app/seed_safety.py, ~ backend/app/main.py, ~ backend/app/workspace.py, + backend/tests/test_safety_workflow.py|GET safety, POST entries and POST reviews. Versioned snapshot, pending and four dispositions, assigned reviewer, patient visibility, stale conflicts and mutation audit. Initial 1/0/0 with authenticated PostgreSQL. Later checks include a linked diabetes prediction and all review decisions. No real prescribing approval.|
|13 · Dashboards · partial|+ frontend/app/safety-report.tsx, ~ frontend/app/page.tsx, ~ frontend/app/workspace-session.tsx, + frontend/e2e/safety.spec.ts, + backend/tests/test_safety_browser.py|Production build passed. Browser workflow 1/0/0 with a request bridge to the FastAPI test client. First test attempt matched two symptom elements. The corrected selector checks the history row. Mobile patient and assigned reviewer paths exercised. The doctor grant UI and direct HTTP Playwright spec still require live verification.|
|14 · Evaluation · partial|+ scripts/evaluate_renal_review.py, ~ backend/tests/test_safety_workflow.py, ~ .gitignore|Synthetic confusion counts and integration checks below. No independent labels, human usability study, penetration test or prospective evaluation.|
|15 · Deployment · partial|~ backend/app/serve.py, ~ README.md, ~ docs/MEDICATION_ROADMAP.md, + docs/RENAL_DEMO.md, + docs/SAFETY_VERIFICATION.md|Disabled Uvicorn access logging in app.serve. Workspace readiness returned exit code 0. Reused docker-compose.yml. Clean Compose deployment and Linux-specific checks remain open.|
|16 · Demonstration · implemented in test environment|~ backend/tests/test_safety_browser.py, ~ backend/tests/test_safety_workflow.py, ~ docs/RENAL_DEMO.md|Authenticated demo checked real database writes, UI, audit and patient disclosure. A server-free browser bridge replaced live HTTP during verification. No clinical approval or real-world use.|

Frontend ownership is shared in the team plan. Anupama P A covers profile, history, course entry, series and API data. Sandhra Reji covers clinician findings, symptoms, evidence, review, responsive presentation and browser tests. Abin Roy covers prediction integration, APIs, rule implementation and backend tests. This division describes responsibilities and makes no claim about individual commits.

## Verification and reproducibility

The full backend rerun with the isolated NumPy 1.26.4 pin passed **518 tests, with 0 failures, 26 skips and 41 warnings** in 192.65 seconds. The final rule revision us-metformin-103-v2 removes review tasks for isolated laboratory or blood pressure increases while keeping the trend displays. It moves source-linked precautions ahead of general observations. After that change the targeted authenticated suite passed **50 tests, with 0 failures, 0 skips and 25 warnings** in 26.74 seconds. This included the synthetic chart, rule, migration round-trip, workspace, patient access, review and browser tests. The final 20-read sample measured 28.1 ms median and 53.1 ms p95. Counts below describe earlier overlapping checks.

Browser captures from backend/tests/test_safety_browser.py are [docs/safety-demo/clinician.png](safety-demo/clinician.png) and [docs/safety-demo/patient.png](safety-demo/patient.png). Set SAFETY_CAPTURE=1 for the opt-in test to regenerate them. The browser fixture also creates a synthetic diabetes model result. Its generation timestamp is independent of the chart cutoff and the prediction never drives a medication rule.

- Python 3.10 failed the earlier StrEnum import. Python 3.12 was used here. Local NumPy 2.5.5 generated a binary compatibility error during optional SHAP import. The demo dependency file pins 1.26.4. That pin was isolated locally and verified with shap._cext. No shared Python installation was changed.
- The broad backend run using the preinstalled environment produced 517 passes, zero failures, 26 skips and 2,538 warnings. A targeted rerun with NumPy 1.26.4 produced 177 passes, zero failures and three skips. The three workspace checks ran separately with authentication enabled.
- With NumPy 1.26.4 and authenticated PostgreSQL, 11 tests passed, zero failed and zero skipped in the workspace, phase 11, patient access, browser and safety workflow suites. Twenty sequential authenticated report reads through TestClient had median 20.0 ms and nearest-rank p95 27.9 ms in this run. No network time, concurrency load or performance guarantee is implied.
- The Next.js production build passed compilation, type checking and static generation. Browser automation exercised login, trend display, label lookup, adding a symptom and course, interaction display, review, logout, patient sign-in, note exclusion and horizontal overflow at 390 px. The bridge serves built assets and calls the real ASGI app in-process. It uses TestClient cookies. It cannot verify network isolation, browser cookie enforcement, a reverse proxy or TLS.
- The scope of scripts/evaluate_renal_review.py is eight selected alert families across 13 synthetic scenarios, scored as presence or absence. TP 10, FP 0, FN 0, TN 94. Precision and sensitivity were both 10/10 for these authored expectations. This excludes generic data gaps, descriptive increases, event counts and unsupported products. The cases were authored alongside the logic. Do not extrapolate to clinical accuracy.
- Remaining skip categories include Linux sandbox and OCR requirements, POSIX FIFO, optional PyTorch and gated research artifacts. Do not pool results from incompatible environment modes.

From the configured root shell in the installation guide, use a dedicated disposable loopback PostgreSQL 16 database. The integration fixtures create and remove schemas. The authenticated tests create synthetic accounts and records. Keep test data separate from demonstration accounts.

```powershell
$env:MEDTWIN_DOCUMENT_TEST_DATABASE_URL = $env:DATABASE_URL
$env:MEDTWIN_AUTH = "0"
& $python -m pytest backend/tests -q -rs
& $python scripts/evaluate_renal_review.py
$env:MEDTWIN_AUTH = "1"
$env:SAFETY_BROWSER = "1"
& $python -m pip install playwright
& $python -m playwright install chromium
& $python -m pytest -s -q backend/tests/test_phase11_workspace.py backend/tests/test_workspace.py backend/tests/test_phase20_patient_access.py backend/tests/test_safety_workflow.py backend/tests/test_safety_browser.py
```

For the optional network test use a separate disposable seeded stack and set SAFETY_DEMO_PASSWORD for the test-only demo-safety and demo-owner fixture identities. Run npm run test:e2e -- safety.spec.ts from frontend. This test changes the synthetic chart. Never reuse actual user credentials for a fixture.

## Open work

Before expanding the demonstration, obtain independent review of references and synthetic labels, verify local licensing, harden the deployment, and test live HTTP and doctor-grant revocation. Add source-backed coverage for other products and therapeutic duplication only after verification. Future research may address FHIR, wearable observations, interoperability, longitudinal modeling, prospective validation and regulatory assessment. None of these is an acceptance claim.
