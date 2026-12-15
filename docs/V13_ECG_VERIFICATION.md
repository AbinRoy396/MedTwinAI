# Verification report • 15 December 2026

Feature branch feature/v13-ecg-analysis, [PR 4](https://github.com/AbinRoy396/MedTwinAI/pull/4). Application commits 602b8e0 and 7455626. See the PR checks for hosted results on the latest revision. Merge and release require separate approval.

## Local evidence

| Check | Result |
|---|---|
| Windows Python 3.12 backend, authentication off | 658 passed, 29 skipped, 42 warnings |
| Authenticated PostgreSQL 16.13 focused suite including v1.2, workspace, grants and migrations | 77 passed, 26 warnings |
| Optional safety browser bridge | 1 passed |
| TypeScript, production build, scoped React hooks lint | Passed |
| Playwright patient change and denied history with mocked requests | 1 passed |
| Live Chromium against FastAPI, Next and PostgreSQL | Synthetic and WFDB at 75 bpm, flat CSV suppression, marker control, zoom, history and restart verified at desktop then mobile widths |
| Independent [benchmark](V13_ECG_EVALUATION.md) | 48 records processed, classifier withheld |

Runs overlap. The default skips include 11 authenticated cases and one optional browser case covered separately. The other 17 require platform isolation, OCR or optional model assets. Local verification does not certify clinical safety. The Next start command issued a standalone packaging warning during local testing.

## Reproduce on Windows

Start with a fresh disposable PostgreSQL 16 database on loopback. Set DATABASE_URL privately to its postgresql+psycopg URL with migration privileges. Never point these commands at shared patient data. Use Python 3.12, Node and npm. Run from the repository root.

~~~powershell
git fetch origin
git switch feature/v13-ecg-analysis
git pull --ff-only origin feature/v13-ecg-analysis
py -3.12 -m venv .venv-ecg
$python = ".\.venv-ecg\Scripts\python.exe"
& $python -m pip install -r backend/requirements-demo.txt pytest playwright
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
& $python scripts/verify_live_ecg.py --disposable
~~~

Keep ports 8373 and 3373 free for the live test. It provisions synthetic data and restarts services. To demonstrate manually after the test, provision an account interactively and start the API.

~~~powershell
& $python scripts/verify_live_twin.py --disposable --provision-only
& $python -m uvicorn app.main:app --host 127.0.0.1 --port 8373 --no-access-log
~~~

From another terminal run `npm.cmd run start --prefix frontend -- -H 127.0.0.1 -p 3373`. Open [the dashboard](http://localhost:3373) and follow the [walkthrough](V13_ECG_USER_GUIDE.md). Stop both servers before regression tests.

## Regression commands

See the [independent release audit](V13_FINAL_RELEASE_AUDIT.md) for the revised code SHA, exact skips and backup evidence. Use disposable test databases. Install the repository's additional test dependencies for broader optional suites. Run the following in the configured PowerShell session. Use a separately migrated database for the optional browser bridge if prior logins have exhausted the shared source quota. Keep the rate limit enabled.

~~~powershell
& $python -m pytest backend/tests/test_ecg.py backend/tests/test_v11_grants.py backend/tests/test_twin_simulation.py backend/tests/test_phase9_roles.py backend/tests/test_phase9_migrations.py backend/tests/test_twin_forecast.py backend/tests/test_twin_multidisease.py backend/tests/test_workspace.py backend/tests/test_phase20_patient_access.py backend/tests/test_phase11_workspace.py backend/tests/test_safety_workflow.py -q
$env:SAFETY_BROWSER = "1"
& $python -m pytest backend/tests/test_safety_browser.py -q
Remove-Item Env:SAFETY_BROWSER
Remove-Item Env:MEDTWIN_AUTH
Remove-Item Env:MEDTWIN_STORAGE
& $python -m pytest backend/tests -q -rs --disable-warnings --tb=short
Push-Location frontend
npx.cmd tsc --noEmit --incremental false
$env:MEDTWIN_WEB_URL = "http://localhost:3378"
$env:ECG_COMPONENT_SERVER = "1"
npx.cmd playwright install chromium
npx.cmd playwright test e2e/ecg.spec.ts --trace off
Pop-Location
~~~

Restore authenticated settings before restarting the demo. Dispose of the local database and credentials after testing. Keep screenshots synthetic.
