# v1.2 verification · 15 December 2026

Windows PowerShell, Python 3.12, NumPy 1.26.4, PostgreSQL 16.13 disposable loopback cluster, Node 26, Next.js 15.5.29 and Chromium. Authentication was enabled for integration and live runs. All completed rows had zero failures. Counts overlap.

| Check | Passed | Skipped |
|---|---:|---:|
| Original forecast tests, verbose | 26 | 0 |
| Full backend, local demo mode with database fixtures and updated pins | 630 | 28 |
| Authenticated forecast, paired service, workspace, grants, clinical role and regression selection | 43 | 0 |
| Isolated PostgreSQL migration suite | 5 | 0 |
| v1.1 opt-in browser compatibility | 1 | 0 |
| [PR integration run](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49477060363) at 966ef74, Linux Compose demo | 545 | 113 |
| Same run, authenticated restored database | 33 | 1 |
| Same run, existing Playwright E2E | 1 | 0 |

Of 28 local skips, 10 authenticated cases and one browser case ran separately. The other 17 require Linux isolation, POSIX FIFO, OCR, Torch or offline model artifacts. The Compose demo excludes additional PostgreSQL fixtures in its JSON-mode regression. Check [PR #3](https://github.com/AbinRoy396/MedTwinAI/pull/3) for the final commit workflow.

The production build and standalone TypeScript check passed after correcting an optional date. A scoped ESLint 8 run using @typescript-eslint/parser 8 and eslint-plugin-react-hooks 5 in an isolated installation checked dashboard and simulator hook rules, dependency lists, duplicate keys, debugger statements and unreachable code. Both files passed after stabilizing dashboard callbacks. No project-wide ESLint configuration was installed.

The first live attempt stopped at indicator selection. After adding an explicit accessible name, the complete live run passed. It signs in, saves an eGFR comparison, selects a date, checks the ALT empty state, restarts both servers and retrieves the original run by ID on mobile. It also checks panel width and service logs. [Desktop](twin-1280.png) · [Mobile](twin-390.png). Browser coverage is sampled. No separate physical tablet or every-indicator browser matrix was tested.

## Final audit additions

The audit identified four npm findings and two affected packages in the resolved Python demo environment. Updated CSS tooling, FastAPI, Starlette and pytest pins passed npm audit and pip-audit against backend/requirements-demo.txt. The optional research stack and historical environment snapshots are outside that result. Fresh installs should use the demo requirements. The scoped lint check covers page.tsx and twin-simulator.tsx.

The standalone forecast endpoints now reject coerced inputs and cap pairwise work. The authenticated selection including both original forecast suites, simulation tests, grants, workspace, safety and restricted role tests passed 43 with zero skips. The live browser run passed at both widths and after application restart. A separate provisioning check exercised the prompt with synthetic input, signed in, read five measurements, saved a comparison and retrieved it.

An early local regression run timed out on the PostgreSQL advisory lock in test_fresh_concurrent_migration_and_replay while other database checks overlapped (629 passed, 1 failed, 28 skipped). The updated full suite and the isolated migration rerun both passed with the original five-second test timeout. Avoid competing migration jobs on the test database.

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
# Optional for manual review before starting the two servers
& $python scripts/verify_live_twin.py --disposable --provision-only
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
