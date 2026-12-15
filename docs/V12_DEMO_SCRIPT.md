# MedTwinAI v1.2.0 · examiner walkthrough

Use fictional data on a private laptop. This demonstration compares mathematical trends. Do not enter patient records or share sessions, passwords or connection strings on the projector.

## Rehearse before the presentation

Use Windows PowerShell with Git, Python 3.12, Node.js 22 or later and PostgreSQL 16 tools on PATH. Start in an empty parent directory. Use a regular Windows user, not an elevated terminal. Allow time for package downloads. Use the release tag rather than a moving development branch.

```powershell
git clone --branch v1.2.0 --single-branch https://github.com/AbinRoy396/MedTwinAI.git MedTwinAI-demo
Set-Location MedTwinAI-demo
git rev-parse HEAD
py -3.12 -m venv .venv
$python = "$PWD\.venv\Scripts\python.exe"
& $python -m pip install -r backend/requirements-demo.txt playwright
& $python -m playwright install chromium
$env:NEXT_PUBLIC_API_URL = "http://localhost:8373"
npm.cmd ci --prefix frontend
npm.cmd run build --prefix frontend
```

Expect commit 1309a56eab45ecc7791f8edef7b6f00e1e025118. Stop on any command failure. Keep the API URL in place during the build because Next.js embeds it in the browser bundle.

### Terminal A · disposable PostgreSQL and API

Stay in the repository root. Confirm initdb and pg_ctl are version 16. Use a fresh directory outside the checkout. At the initdb prompt choose a unique database password and keep it private.

```powershell
initdb.exe --version
pg_ctl.exe --version
$pg = Join-Path $env:LOCALAPPDATA "MedTwinAI-v120-demo-pg"
if (Test-Path -LiteralPath $pg) { throw "Use the restart instructions for an existing demo cluster." }
initdb.exe -D $pg -U demo -A scram-sha-256 -E UTF8 -W
pg_ctl.exe -D $pg -l "$pg\server.log" -o "-h 127.0.0.1 -p 55494" -w start
```

For subsequent starts, set $pg as above and use only the pg_ctl start command if the cluster is stopped. Never initialize an existing database. For every new API shell, restore these variables. At the private prompt enter the same database password.

```powershell
$python = "$PWD\.venv\Scripts\python.exe"
$env:PYTHONPATH = ".;backend"
$env:MEDTWIN_AUTH = "1"
$env:MEDTWIN_AUTH_COOKIE_SECURE = "1"
$env:MEDTWIN_STORAGE = "postgres"
$env:BACKEND_CORS_ORIGINS = "http://localhost:3373"
$env:NEXT_PUBLIC_API_URL = "http://localhost:8373"
$secret = Read-Host "Local demo database password" -AsSecureString
$encoded = [uri]::EscapeDataString([System.Net.NetworkCredential]::new("",$secret).Password)
$env:DATABASE_URL = "postgresql+psycopg://demo:$encoded@127.0.0.1:55494/postgres"
Remove-Variable encoded,secret
& $python -m app.migrate
& $python scripts/verify_live_twin.py --disposable --provision-only
```

Provision once per reviewer. Choose a separate 16–128 character password. Keep the generated reviewer username. This creates a synthetic owner, assignment and five eGFR observations. Reuse the same account after a restart. Provisioning again creates a different patient.

Before starting the interactive servers you can rehearse the automated browser test and print the evaluation. The verifier creates separate users, starts and stops its own servers and refreshes the two screenshot files in the demo checkout.

```powershell
& $python scripts/verify_live_twin.py --disposable
& $python scripts/evaluate_twin.py
```

Start the API and leave this terminal running.

```powershell
& $python -m uvicorn app.main:app --host 127.0.0.1 --port 8373 --no-access-log
```

### Terminal B · frontend

In a separate PowerShell window in the same checkout, run the following. The frontend needs no database secret.

```powershell
npm.cmd run start --prefix frontend -- -H 127.0.0.1 -p 3373
```

Visit http://localhost:3373 in Chromium. Sign in using the generated reviewer account. Use localhost consistently in the browser. Stop both servers with Ctrl+C after the session. In terminal A run the following to remove the process variable and stop the isolated cluster. The files remain available for a later rehearsal.

```powershell
Remove-Item Env:DATABASE_URL
pg_ctl.exe -D $pg -m fast -w stop
```

## Five-minute demonstration

| Time | Action and expected screen |
|---|---|
| 0:00–0:45 | State the research scope. Sign in and select Synthetic · declining. Expand Digital twin · Experimental trends. |
| 0:45–1:45 | Choose eGFR, 90 days, 30-day steps and 1.2×. Select Compare and save. Show the five white observations, 88, 85, 86, 81 and 80 mL/min/1.73 m². |
| 1:45–2:45 | Move the projection selector to 30 June 2025. A shows 76 and B shows 73.8. Explain that the final difference of −2.6 belongs to day 90. Shading is illustrative. |
| 2:45–3:30 | Close and reopen the panel. Select the newest saved eGFR run. The same inputs, series and projections return. |
| 3:30–4:15 | Change to ALT and compare. The empty series returns an insufficient-data explanation. In a private window show the sign-in gate. |
| 4:15–5:00 | Report that carrying forward the last value won on the synthetic benchmark. Explain why treatment effects and calibrated risk cannot be inferred. |

## Ten-minute demonstration

| Time | Action and expected screen |
|---|---|
| 0:00–1:00 | Introduce the problem and walk through Next.js, the FastAPI authorization layer and PostgreSQL. |
| 1:00–2:00 | Sign in, identify the assignment and distinguish the twin vital series from the separate medication safety chart. |
| 2:00–3:00 | Generate the five-minute example. Open the readings table. Explain dates, units, exclusions and the minimum of three distinct readings over 60 days. |
| 3:00–4:00 | Compare the solid and dashed curves. Change the date selector and read the bounds aloud. |
| 4:00–5:00 | Repeat at 1.0×. A and B coincide. Restore 1.2× and explain the refitted intercept. |
| 5:00–6:00 | Reopen both saved runs. Point out the time, method version and saved settings. Explain how a fingerprint links a result to its original measurements. |
| 6:00–7:00 | Switch to ALT. Discuss missing information. Return to eGFR to show filtering by indicator. |
| 7:00–8:00 | In a signed-out private window open http://localhost:8373/digital-twin/demo/experimental-simulation. Expect HTTP 401. Explain that automated tests separately check wrong assignments and expired or revoked grants. |
| 8:00–9:00 | Present the evaluation table and compare the two eGFR horizons. Explain the cutoff and the last-value benchmark. |
| 9:00–10:00 | Summarize limitations, next experiments and why no medication or dose is recommended. |

## Viva briefing

1. **Problem.** A list of readings makes it hard to see changes over time and to separate observations from model output.
2. **Objective.** Make the calculation inspectable, reproducible and limited to authorized users.
3. **Architecture.** The React dashboard sends authenticated requests to FastAPI. PostgreSQL stores the patient, observations, runs and audit events.
4. **Digital twin.** A dated representation of a patient's records supports repeatable comparisons. It does not reproduce individual physiology.
5. **Coverage.** Kidney uses eGFR. Diabetes uses glucose and HbA1c. Cardiovascular uses systolic blood pressure and LDL. Liver uses ALT, AST and bilirubin. Respiratory uses oxygen saturation and respiratory rate.
6. **Algorithm.** Compute each pair's change per elapsed day, take the median rate and fit the median intercept relative to the last reading. This reduces the influence of individual extreme slopes.
7. **Scenarios.** A extrapolates that rate. B multiplies the rate and refits the intercept. The last-value benchmark used in evaluation is different from A.
8. **Explanation.** Show the source dates, units, slope, assumptions and illustrative bounds. A residual-based display range has no guaranteed coverage.
9. **Security.** The server checks the session, assignment or live doctor grant and patient ID. Stored history also requires current access.
10. **Testing.** Unit, API, role, migration, browser and restart tests address different failures. Their counts overlap.
11. **Findings.** At 30 days eGFR MAE was 3.587 for the trend and 2.286 for last value. The synthetic curves include oscillation and slope changes. A long-history slope can lag a turning point and amplify errors as the horizon increases. Persistence can perform well when the latest value is close to the next one. This is a plausible explanation, not a demonstrated causal mechanism. A simple benchmark prevents claiming benefit from complexity alone.
12. **Future work.** Evaluate patient-disjoint longitudinal cohorts with delayed records, compare shorter windows and nonlinear alternatives, and validate empirical coverage before considering clinical claims.

## Troubleshooting

- **No readings.** Choose the clinician printed by the provisioning command and the eGFR indicator. A safety-only seed does not create the twin readings.
- **Sign-in fails.** Verify both ports, localhost origin, authentication and cookies. Rebuild after changing NEXT_PUBLIC_API_URL. Never disable authorization to make a demo work.
- **Database unavailable.** Check pg_ctl status, port 55494 and the private password. Run migrations without another test job competing for the migration lock.
- **History appears empty.** Check the indicator filter and reviewer's current assignment. Use the same database and patient after restarting.
- **Port in use.** Stop the manual servers before running the automated verifier. Do not terminate unrelated applications.
- **Presentation fallback.** Show the tagged desktop and mobile screenshots in docs and identify them as recorded verification evidence.
