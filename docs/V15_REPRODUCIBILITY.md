# Clean-checkout reproduction

Windows PowerShell. Verified on Python 3.12.10, NumPy 1.26.4, SciPy 1.17.1, pandas 2.2.3, scikit-learn 1.7.2, PostgreSQL 16.13, Node 26.13.0 and Chromium. CI uses Python 3.11 in Docker and Node 22. Direct scientific requirements are pinned in backend/requirements-demo.txt and JavaScript uses package-lock.json. Test tooling and the operating system can vary. Use the checked-out feature branch and a private, new data directory outside every repository.

~~~powershell
git fetch origin
git switch feature/v15-stroke-sepsis-validation
py -3.12 -m venv .venv-research
$python = ".\.venv-research\Scripts\python.exe"
& $python -m pip install -r backend/requirements-demo.txt playwright
& $python -m playwright install chromium
$env:PYTHONPATH=".;backend"
$env:OPENBLAS_NUM_THREADS="1"
$env:OMP_NUM_THREADS="1"
$data="D:/MedTwinAI-v15-reproduction"
~~~

## Real-data statistical experiment

Read the [source agreements](V15_DATASET_GOVERNANCE.md) before downloading public files. No credentials are needed. Stop if the terms or permitted purpose differ. Do not upload raw records or the private predictions folder.

~~~powershell
& $python -m scripts.v15_fetch $data
& $python -m scripts.v15_train $data fit
& $python -m scripts.v15_train $data score
& $python -m scripts.v15_verify $data
& $python -m scripts.v15_package $data
~~~

Run each step only if the previous one succeeded. Fetch reproduces the Phase 25 exclusion draw, samples with seeds 1500/1501 and creates inputs.json. Fit verifies the pinned manifest and each file, builds eligibility and partitions in memory, selects two separate logistic models by validation loss and writes per-task seals. It refuses to overwrite a seal. Score checks seals, writes private keyed predictions and aggregate reports, then calculates patient-unit intervals with 1,000 seeded draws. The verifier needs assertions enabled and compares with the committed artifacts. Packaging checks for identical bytes before reusing an existing version. Never relax hashes to work around changed upstream files. Numerical libraries or platform changes can also change byte-level hashes. Investigate in a new directory and preserve the historic release. No live API needs these datasets.

## Local synthetic workspace

Set DATABASE_URL privately to a new empty PostgreSQL 16 loopback database using postgresql+psycopg. Use a disposable schema owner for fixtures and migrations. Do not use production credentials.

~~~powershell
$env:MEDTWIN_DOCUMENT_TEST_DATABASE_URL=$env:DATABASE_URL
$env:MEDTWIN_STORAGE="postgres"
$env:MEDTWIN_AUTH="1"
$env:NEXT_PUBLIC_API_URL="http://localhost:8373"
$env:BACKEND_CORS_ORIGINS="http://localhost:3373"
& $python -m app.migrate
npm.cmd ci --prefix frontend
npm.cmd run build --prefix frontend
& $python scripts/verify_v15.py --disposable
~~~

Keep both ports free during live verification. This creates explicitly opted-in synthetic fixtures, starts services, submits both API payloads, checks review and timeline retrieval after restart and writes four synthetic screenshots. For interactive API inference run the [demo](V15_DEMO_SCRIPT.md), then use the signed-in browser console on localhost:3373. Replace the chart placeholder with the assigned fictional patient ID. The script uses cookies and writes one synthetic run. Never paste credentials.

~~~javascript
const endpoint = "http://localhost:8373/digital-twin/CHART_ID/experimental-v15"
const post = body => fetch(endpoint,{method:"POST",credentials:"include",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)}).then(r=>r.json())
const common = {synthetic:true,age:58,landmark:"2025-06-15T06:00:00Z"}
await post({...common,task:"stroke",survey_sex:2,bmi:27,hypertension:1})
await post({...common,task:"sepsis",hours:Array.from({length:6},(_,i)=>({hour:i+1,HR:88+i,Resp:18,SBP:120,O2Sat:96}))})
~~~

## Regression commands

Run without competing database migrations. Start with authenticated settings and separate disposable databases for live tests and the optional bridge to avoid exhausting shared login limits.

~~~powershell
& $python -m pytest backend/tests/test_v15.py backend/tests/test_medication_screen.py backend/tests/test_ecg.py backend/tests/test_v11_grants.py backend/tests/test_twin_simulation.py backend/tests/test_phase9_roles.py backend/tests/test_phase9_migrations.py backend/tests/test_twin_forecast.py backend/tests/test_twin_multidisease.py backend/tests/test_workspace.py backend/tests/test_phase20_patient_access.py backend/tests/test_phase11_workspace.py backend/tests/test_safety_workflow.py -q --tb=no
& $python scripts/verify_live_medication.py --disposable
& $python scripts/verify_live_ecg.py --disposable
Push-Location frontend
npx.cmd tsc --noEmit --incremental false
npx.cmd playwright install chromium
$env:MEDTWIN_WEB_URL="http://localhost:3378"
$env:ECG_COMPONENT_SERVER="1"
npx.cmd playwright test e2e/research.spec.ts e2e/ecg.spec.ts e2e/medication-screen.spec.ts --trace off
Pop-Location
$env:MEDTWIN_AUTH="0"
$env:MEDTWIN_STORAGE="json"
& $python -m pytest backend/tests -q -rs --disable-warnings --tb=no
~~~

The last settings are for tests only. Restore authentication before any demonstration. The optional safety browser bridge uses SAFETY_BROWSER=1 with a freshly migrated authenticated database. The broader suite also has optional offline ML, OCR and Linux prerequisites. Do not add real datasets to CI.
