# v1.2 verification · 15 December 2026

Windows PowerShell, Python 3.12, NumPy 1.26.4, PostgreSQL 16.13 disposable loopback cluster, Node 26, Next.js 15.5.29 and Chromium. Authentication was enabled for integration and live runs. All completed rows had zero failures. Counts overlap.

| Check | Passed | Skipped |
|---|---:|---:|
| Original forecast tests, verbose | 26 | 0 |
| Full backend, local demo mode with database fixtures | 628 | 28 |
| Paired service, API and grant regression | 4 | 0 |
| Authenticated workspace, clinical grant roles and regression selection | 15 | 0 |
| [Initial PR integration run](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49468594608) at ec13aa7, Linux Compose demo | 543 | 113 |
| Same run, authenticated restored database | 31 | 1 |
| Same run, existing Playwright E2E | 1 | 0 |

Skips cover separate authenticated configurations, opt-in browser, Linux deployment, OCR and research, runtime and model artifact tests. The full local run began before the last restricted-role grant update. The dedicated authenticated selection includes test_phase9_roles.py after that update. Check [PR #3](https://github.com/AbinRoy396/MedTwinAI/pull/3) for the final commit workflow.

The production build and standalone TypeScript check passed after correcting an optional date. A scoped ESLint 8 run using @typescript-eslint/parser 8 and eslint-plugin-react-hooks 5 in an isolated installation checked dashboard and simulator hook rules, dependency lists, duplicate keys, debugger statements and unreachable code. Both files passed after stabilizing dashboard callbacks. No project-wide ESLint configuration was installed.

The first live attempt stopped at indicator selection. After adding an explicit accessible name, the complete live run passed. It signs in, saves an eGFR comparison, selects a date, checks the ALT empty state, restarts both servers and retrieves the original run by ID on mobile. It also checks panel width and service logs. [Desktop](twin-1280.png) · [Mobile](twin-390.png). Browser coverage is sampled. No separate physical tablet or every-indicator browser matrix was tested.

## Local commands

Run from a clean checkout. Supply DATABASE_URL privately as a SQLAlchemy postgresql+psycopg URL pointing to an empty, disposable loopback PostgreSQL database. The test account must own the test schema and support role provisioning. Do not reuse a production database.

```powershell
git fetch origin
git switch feature/v12-digital-twin-forecast
git pull --ff-only origin feature/v12-digital-twin-forecast
py -3.12 -m venv .venv-v12
$python = ".\.venv-v12\Scripts\python.exe"
& $python -m pip install -r backend/requirements-demo.txt playwright
& $python -m playwright install chromium
$env:PYTHONPATH = ".;backend"
$env:MEDTWIN_AUTH = "1"
$env:MEDTWIN_STORAGE = "postgres"
$env:MEDTWIN_DOCUMENT_TEST_DATABASE_URL = $env:DATABASE_URL
$env:NEXT_PUBLIC_API_URL = "http://localhost:8373"
& $python -m app.migrate
npm.cmd ci --prefix frontend
npm.cmd run build --prefix frontend
Push-Location frontend
npx.cmd tsc --noEmit --incremental false
Pop-Location
& $python scripts/evaluate_twin.py
& $python scripts/verify_live_twin.py --disposable
& $python -m pytest backend/tests/test_twin_forecast.py backend/tests/test_twin_multidisease.py -v
& $python -m pytest backend/tests/test_twin_simulation.py backend/tests/test_v11_grants.py backend/tests/test_workspace.py backend/tests/test_phase20_patient_access.py backend/tests/test_phase11_workspace.py backend/tests/test_safety_workflow.py backend/tests/test_phase9_roles.py -q
$env:MEDTWIN_AUTH = "0"
$env:MEDTWIN_LOCAL_DEVELOPMENT = "1"
& $python -m pytest backend/tests -q
$env:MEDTWIN_AUTH = "1"
Remove-Item Env:MEDTWIN_LOCAL_DEVELOPMENT
```

The verifier starts and stops its own FastAPI and Next.js processes on ports 8373 and 3373. For interactive use with existing synthetic clinician accounts, start the following in separate shells inheriting the same authenticated environment. Use localhost, enable secure cookies and keep ports free. Select a patient with dated twin vital signs. A medication safety fixture alone does not populate the vital series.

```powershell
$env:BACKEND_CORS_ORIGINS = "http://localhost:3373"
& $python -m uvicorn app.main:app --host 127.0.0.1 --port 8373 --no-access-log
# Second shell
npm.cmd run start --prefix frontend -- -H 127.0.0.1 -p 3373
```

No prospective patient validation, calibrated interval, causal intervention model or clinical deployment certification was performed. See [evaluation](V12_EVALUATION.md) before interpreting these projections.
