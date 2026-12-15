# Verification and independent audit • 15 December 2026

**READY WITH LIMITATIONS for a supervised synthetic demonstration only.** Clinical use is outside scope. Publication requires final green CI and explicit approval. Check the PR description for the audited branch SHA and exact hosted run links. v1.3.0 remains the stable baseline.

## Local setup

Start from the feature branch in Windows PowerShell at repository root. Provide a private DATABASE_URL for a fresh disposable PostgreSQL 16 database on 127.0.0.1, using the postgresql+psycopg driver and migration privileges. Never run synthetic verification on production. Install Python 3.12 and Node with npm. The broader repository has optional dependencies beyond the demo set.

~~~powershell
git fetch origin
git switch feature/v14-medication-safety
py -3.12 -m venv .venv-med
$python = ".\.venv-med\Scripts\python.exe"
& $python -m pip install -r backend/requirements-demo.txt playwright
& $python -m playwright install chromium
$env:PYTHONPATH = ".;backend"
$env:MEDTWIN_STORAGE = "postgres"
$env:MEDTWIN_AUTH = "1"
$env:MEDTWIN_DOCUMENT_TEST_DATABASE_URL = $env:DATABASE_URL
$env:NEXT_PUBLIC_API_URL = "http://localhost:8373"
$env:BACKEND_CORS_ORIGINS = "http://localhost:3373"
& $python -m app.migrate
npm.cmd ci --prefix frontend
npm.cmd run build --prefix frontend
& $python scripts/verify_live_medication.py --disposable
& $python scripts/verify_live_ecg.py --disposable
~~~

These scripts start and stop the local servers, seed synthetic accounts and overwrite their respective screenshots. Reserve ports 3373 and 8373. Use [the evaluation commands](V14_MEDICATION_EVALUATION.md) for offline scoring and optional public provenance checks. The [walkthrough](V14_DEMO_SCRIPT.md) includes manual provisioning.

## Test commands

~~~powershell
& $python -m pytest backend/tests/test_medication_screen.py backend/tests/test_ecg.py backend/tests/test_v11_grants.py backend/tests/test_twin_simulation.py backend/tests/test_phase9_roles.py backend/tests/test_phase9_migrations.py backend/tests/test_twin_forecast.py backend/tests/test_twin_multidisease.py backend/tests/test_workspace.py backend/tests/test_phase20_patient_access.py backend/tests/test_phase11_workspace.py backend/tests/test_safety_workflow.py -q --disable-warnings --tb=short
Push-Location frontend
npx.cmd tsc --noEmit --incremental false
npx.cmd playwright install chromium
$env:MEDTWIN_WEB_URL = "http://localhost:3378"
$env:ECG_COMPONENT_SERVER = "1"
npx.cmd playwright test e2e/ecg.spec.ts e2e/medication-screen.spec.ts --trace off
Pop-Location
$env:MEDTWIN_AUTH = "0"
$env:MEDTWIN_STORAGE = "json"
& $python -m pytest backend/tests -q -rs --disable-warnings --tb=short
~~~

For the optional safety bridge use another migrated disposable workspace, set both database variables to it, restore authenticated PostgreSQL settings and run `$env:SAFETY_BROWSER="1"` then `& $python -m pytest backend/tests/test_safety_browser.py -q --tb=no`. Use the authenticated settings in a fresh shell for subsequent demos. Keep credential-bearing test failure logs private.

## Local audit results

| Run | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Full backend | 679 | 0 | 30 |
| Authenticated PostgreSQL including v1.3 and grants | 99 | 0 | 0 |
| Optional safety bridge | 1 | 0 | 0 |
| Mocked patient-switch and denial browser tests | 2 | 0 | 0 |

Suites overlap. The full run emitted 42 warnings, the authenticated run 26. Default skips cover 12 authenticated cases and one optional bridge exercised separately, four Linux deployment cases, two local OCR cases, seven trusted offline workflow cases, two Torch modules, one isolated PDF pilot and one FIFO case. The first combined run had two rate-limited logins. The added test group now uses a separate simulated client address. No production throttle was changed. Two authenticated reruns passed.

Production build, TypeScript no-emit check and scoped ESLint rules for hooks, duplicate keys, debugger and unreachable code passed on page.tsx and medication-screen.tsx. Next emitted its standalone packaging warning during local start. Browser checks exercised accessible labels, Enter-key expansion, patient changes and overflow at 1280 and 390 pixels. No formal accessibility certification was attempted.

## Separate audit findings

- **Release-blocking** — No unresolved blocker found in the checked synthetic scope. The local evaluation reran from both command-line entry points. Results matched earlier serialized outputs. An independent count of explicit correct predictions and abstentions reproduced 3/30 and 24/30. Scikit-learn independently agreed on positive precision, recall and F1. Rechecked all 11 SPL records and RxNorm links online. No application path imports benchmark labels.
- **High research limitation** — Six missed warnings include a labeled contraindication. Each returns insufficient information. No negative inference is made from a missing pair. Retain human review and never use this to clear a prescription.
- **Medium** — Chart dates reflect a synthetic snapshot. Limited class, allergy, dose, form and condition coverage prevent comprehensive interpretation. Documented in the interface and guide.
- **Low** — Local standalone warning and partial accessibility review. Broader OS and ML test coverage requires separate environments.
- **Research limitation** — Related label language and curated cases limit independence. No clinician adjudication, representative utilization or authorized longitudinal response cohort. No personalized treatment model.

On PostgreSQL 16.13 the first 16 migrations were installed in an isolated database. A deliberate index-name collision caused migration 017 to fail. The ledger stayed at 16 and the new table was absent. After removing that fixture, upgrade and replay left 17 ledger entries and the history index. Tests verified unauthorized, cross-patient, denied and revoked access, generic validation errors, stale or conflicting evidence, oversized lists and history after reference failure.

Live Chromium exercised actual FastAPI, Next.js and PostgreSQL. The synthetic reviewer added two hypothetical drugs, inspected three distinct pair outcomes and a context warning, saved and retrieved history after restarting services, and confirmed one original chart course remained. The ECG panel still returned 75 bpm with classification withheld. The separate v1.3 ECG rehearsal also passed. [Desktop](medication-1280.png) · [Mobile](medication-390.png).
