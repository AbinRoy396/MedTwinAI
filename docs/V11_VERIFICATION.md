# MedTwinAI v1.1 academic verification

15 December 2026 · Synthetic records only · [Baseline](V11_BASELINE_AUDIT.md) · [Security](V11_SECURITY_AUDIT.md) · [Evidence](V11_MEDICATION_COVERAGE.md) · [Reviewer worksheet](V11_CLINICAL_REVIEW_PACKAGE.md)

## Architecture and release scope

Next.js 15 and React 19 present patient and clinician views. FastAPI routes authenticate the session and authorize patient access. PostgreSQL 16 stores clinical history, model outputs, grants and review events. GET /digital-twin/{patient_id} presents longitudinal information. The safety projection is a dated synthetic chart with its own medications, conditions, allergies, symptoms and observations. It is separate from raw clinical ingestion. GET /patients/{patient_id}/safety joins the report with prediction history. POST entries and reviews under that path record new evidence and decisions. Only reviewed findings reach patients. GET /medications/search and /medications/{drug_id}/references serve selected US labels to authorized clinicians.

The medication-safety-1.1.0 bundle extends three products to ten. Migrations 013 and 014 retain earlier evidence and review history. An existing synthetic database needs a reference refresh after migration. The release checks add no schema changes or new routes. Evidence integrity checks compare the stored reference, rule, partner and adverse-effect projections. Unsupported pairs remain unknown. No automated dose adjustment, treatment selection or attribution of kidney changes to medication.

## Executed checks

Windows, Python 3.12 with NumPy 1.26.4, Node 26.13.0, Next.js 15.5.29, PostgreSQL 16.13 and Playwright Chromium. All rows below had zero failures. Runs overlap and must not be added together.

| Run | Passed | Skipped | Scope |
|---|---:|---:|---|
| Final local backend at 5078677 | 600 | 27 | Auth off, disposable PostgreSQL fixtures, 627 collected including all ten pin tests |
| Authenticated selection | 146 | 1 | Grants, isolation, concurrent review, rollback, safety and workspace |
| Explicit v1.1 and opt-in browser | 51 | 0 | 50 v1.1 tests and production bundle browser |
| Catalog pins | 10 | 0 | Every declared oral strength, route and form, version, identifier, aliases |
| Disease and API subset | 32 | 0 | test_disease_models.py and test_api.py |
| [GitHub PR run 49461228590](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49461228590) at 5078677 | 515 | 112 | Linux Compose demo regression |
| Same run, restored database | 28 | 1 | Authenticated medication and workspace checks |

Local npm ci and npm run build succeeded. GitHub also executed production build, container isolation, migrations, one browser test, pg_dump and restore with prediction and twin assertions. Local PostgreSQL binaries lacked dump tools. Auth-dependent tests were rerun separately. Remaining skips include Linux isolation, OCR, research and optional model artifacts. Check the latest PR run for changes since the recorded commit.

The seven disease smoke tests exercise heart, diabetes, kidney, liver, pneumonia, stroke and sepsis output contracts. API tests cover named inputs, invalid ranges, explanations, review and prediction history. The live workflow exercised diabetes. Public-data benchmarks, synthetic demonstrations and candidate model versions have different provenance. Per-model retraining reproducibility, missing-data behavior across every model and clinical performance remain unverified. No model was retrained.

The synthetic evaluator compares 29 cases against 19 selected finding families. Across 551 case-family combinations it reported 31 true positives, 520 true negatives, zero false positives and zero false negatives. These are author-defined software expectations. They cannot estimate clinical accuracy or overall drug coverage.

## Reproduction and live evidence

Follow [setup](RENAL_DEMO.md) for Python dependencies, an empty disposable PostgreSQL database, DATABASE_URL and PYTHONPATH. Use MEDTWIN_STORAGE=postgres and MEDTWIN_AUTH=1 for live testing. Keep credentials private. Run from the repository root in PowerShell with Playwright installed.

```powershell
python -m app.migrate
python -m app.refresh_safety --synthetic-only
python -m playwright install chromium
$env:NEXT_PUBLIC_API_URL="http://localhost:8373"
npm.cmd ci --prefix frontend
npm.cmd run build --prefix frontend
python -m pytest backend/tests/test_v11.py backend/tests/test_catalog_release.py -v
python scripts/evaluate_renal_review.py
python scripts/verify_live_safety.py --disposable
```

For the broader regression use a separate shell with MEDTWIN_AUTH=0 and MEDTWIN_DOCUMENT_TEST_DATABASE_URL pointing to the disposable database. Run python -m pytest backend/tests -q -rs. For authenticated checks restore MEDTWIN_AUTH=1, enable SAFETY_BROWSER=1 and run the safety, v11, medication reference, workspace and phase 20 patient access tests.

The verifier starts FastAPI on localhost port 8373 and Next.js on 3373. It checks HTTP, database and browser results, restarts both application processes and checks log hygiene. The first expanded run failed opening a second tab. Explicit Playwright context creation fixed that harness issue and the complete rerun passed. Grant approval, revocation and expiry checks use browser-context HTTP requests and controlled database fixtures. Registration and all grant controls were not exercised through visual forms.

[A · Kidney decline](safety-v11/declining.png) · [B · Interaction](safety-v11/dual.png) · [C · Allergy](safety-v11/allergy.png) · [D · Symptom](safety-v11/symptom.png) · [E · Missing evidence](safety-v11/missing.png) · [F · Patient release](safety-v11/released.png) · [G · Denied API response](safety-v11/denied.png) · [H · Restored history](safety-v11/restart.png)

## Remaining scope

The ten selected product records are partial. Review updated labels, expand jurisdiction coverage and obtain independent adjudication before clinical claims. Independent review is separate from academic completion. Production security testing, deployment certification and regulatory approval remain outside this demonstration.
