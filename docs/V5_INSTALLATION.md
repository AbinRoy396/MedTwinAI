# Windows startup

From the repository root with Python 3.12, Node 22 and npm. Use an unused virtual environment. Ports 3000 and 8000 must be free.

~~~powershell
py -3.12 -m venv .venv-v5
.\.venv-v5\Scripts\python.exe -m pip install -r backend\requirements-v5-windows.txt
.\.venv-v5\Scripts\python.exe -m pip check
npm.cmd ci --prefix frontend
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Start-MedTwinAI.ps1 -Mode Demo -Python .\.venv-v5\Scripts\python.exe
~~~

Open http://127.0.0.1:3000. The demo rebuilds Next, uses CPU, loopback only, temporary JSON and no login. Synthetic inputs only. Ctrl+C stops both children. Append -SmokeTest to check readiness and exit. Free occupied ports yourself, never kill unknown listeners. Build dependencies must be installed before startup.

## Persistent local research workspace

Use Docker Desktop with Compose v2. Follow [workspace setup](V4_INSTALLATION.md). Create .env from .env.example only if absent. Use a unique local password matching the database URL. Keep secrets untracked. Back up existing volumes before migration. Use a disposable synthetic workspace first.

~~~powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Start-MedTwinAI.ps1 -Mode Workspace
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Start-MedTwinAI.ps1 -Mode Check
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\Start-MedTwinAI.ps1 -Mode Stop
~~~

Workspace validates Compose, waits for db, runs migrations and starts services. Stop preserves volumes. On failure inspect docker compose ps locally. Avoid sharing raw logs. Windows Docker Desktop startup remains unverified here.

## Revision history

Workspace migration 019 adds the twin revision journal. Apply migrations through Workspace mode before testing the journal. Demo uses temporary storage. For the benchmark and experiment commands see [completion log](V5_COMPLETION_LOG.md).

## Encounter journal update

Workspace mode applies migration 020 for research encounter ownership. Native Demo mode has dependency preflight and explicit occupied-port errors. Journal use requires authenticated persistent storage and the required patient grants. The clean native startup health check passed. Windows Docker Desktop remains unavailable on the evaluation host.

## Local completion check

The native Windows launcher rebuilt and started both loopback services successfully using the existing clean pinned environment. The CI-only Docker stage adds coverage tooling. The standard Workspace mode still uses the ordinary demo target. Local Docker and PostgreSQL executables are unavailable on the current host.

Fresh environment: py -3.12 -m venv, pinned requirements install, pip check, npm ci, and Start-MedTwinAI.ps1 -Mode Demo -SmokeTest succeeded. The production build and subsequent nine browser tests passed on the synthetic demo. The authenticated Windows Docker workspace still requires a locally installed engine.
