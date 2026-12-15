# Medication Safety v1.0 verification

See the [v1.1 academic release report](V11_VERIFICATION.md) for the ten-product catalog, verified workflows, screenshots and remaining limits. Earlier counts describe historical versions.

## Starting point

14 December 2026 · research/publication-upgrade at be86efc. Local research edits, Phase 1–16 source, tests and documents existed outside HEAD. Preserved all prior work. Existing charts, label lookup, reviews, migration 013 and the two retired prescribing routes were confirmed. Single-product matching, missing interaction coverage, limited organ logic and a server-free browser bridge remained.

Before editing, applied existing migrations to a new loopback PostgreSQL 16.13 cluster. With Python 3.12 and isolated NumPy 1.26.4, the safety, reference and workflow selection passed 64 tests. API and medication regressions passed 43. No skips or failures. Next.js production build passed. Docker was unavailable.

## Verdict

**Partially complete for v1.0.** The supported synthetic workflows run through real HTTP. No independent clinical adjudication or deployment approval has occurred. Exact product coverage, symptom matching and the evidence gates below bound the results. An absence of alerts never clears a medicine. The legacy academic catalog has broader, unverified content and remains separate from the v1.0 rules. No prescription, personalized dose calculation, automatic drug selection or determination of causality is available.

## Live demonstration

These captures came from the production Next.js bundle in Chromium, FastAPI running under Uvicorn, and an isolated PostgreSQL 16.13 cluster. No request interception was used. Click a case for its screenshot.

|Case|Observed result|
|---|---|
|[A · Declining kidney measurements](safety-v1/declining.png)|Type 2 diabetes, metformin, eGFR 65 to 39 and creatinine 1.1 to 1.7. The renal review records missing UACR. Neither CKD nor medication causation was inferred from the trend.|
|[B · Dual blockade](safety-v1/dual.png)|Zestril and Cozaar normalized to lisinopril and losartan. A combined interaction and therapeutic duplication review links to section 7.4.|
|[C · Allergy](safety-v1/allergy.png)|Metformin ingredient and recorded allergy match. Reaction confirmation remains necessary.|
|[D · Reported symptom](safety-v1/symptom.png)|Diarrhea followed recorded exposure. The label documents the effect. The patient's cause remains uncertain.|
|[E · Missing monitoring](safety-v1/missing.png)|Missing renal data and unsupported lookup. After capture, the browser rejected an invalid unit and accepted a synthetic UACR result in mg/g.|
|[F · Released result](safety-v1/released.png)|The reviewer explicitly selected sharing with a reason. A stale write failed. The mobile owner saw the released finding after both application services restarted. No private notes, clinician controls or other patient records appeared.|

For A–E the verifier checks each authenticated API response, an exact finding in PostgreSQL, browser explanation and evidence, anonymous denial and corresponding successful audit event. F additionally checks the review audit count, isolation, secure session cookie and persistence. Logs are scanned for the generated identifiers, passwords, private note and traceback marker. This is a scoped check, not assurance that every potential disclosure is prevented.

### Reproduce locally

Use the [setup guide](RENAL_DEMO.md) for Python dependencies and the PostgreSQL URL. Use a disposable PostgreSQL 16 database on 127.0.0.1 or localhost. The verifier writes fictional charts and accounts, applies migrations and replaces the six screenshots. It leaves the database running for inspection. No fixed credentials are required. Use free ports 3373 and 8373. Build the frontend with the URL below even if a different value exists in frontend/.env.local.

```powershell
$env:PYTHONPATH = ".;backend"
$env:MEDTWIN_AUTH = "1"
$env:MEDTWIN_STORAGE = "postgres"
$env:MEDTWIN_LOCAL_DEVELOPMENT = "0"
$env:MEDTWIN_DOCUMENT_TEST_DATABASE_URL = $env:DATABASE_URL
$env:NEXT_PUBLIC_API_URL = "http://localhost:8373"
& $python -m pip install playwright
& $python -m playwright install chromium
Push-Location frontend
npm.cmd ci
npm.cmd run build
Pop-Location
& $python scripts/verify_live_safety.py --disposable
& $python scripts/evaluate_renal_review.py
```

Use the Python executable from the guide. For ordinary manual use rebuild for port 8000 as in the guide. The live verifier starts and stops both child services, uses localhost cookies and never needs a public tunnel. PostgreSQL remained up during the restart check. The run used installed dependencies with the isolated NumPy pin. A clean machine installation and Compose are unverified.

## Supported knowledge

Manual retrieval date 14 December 2026. US DailyMed SPL summaries are product-specific, partial and pending review. The dose reference links to the section for the indication and relevant restrictions. No numeric dose is generated from the patient chart.

|Source|Version and publication|Selected checks|
|---|---|---|
|[Metformin hydrochloride](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ed6e6f87-ddd7-4c9d-a263-47154d3a9478)|103 · 3 Dec 2026|Immediate release only. Sections 2.4, 4, 5.1, 5.2, 6.1, 7 and 8.7. Renal restrictions, metabolic acidosis, hypersensitivity, hepatic and acute cardiovascular context, selected symptoms and topiramate interaction.|
|[Zestril](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=838c2d78-d2d8-4981-9ec9-e50ef9e1a5d8)|2 · 5 May 2025|Lisinopril tablets. Sections 4, 5.1–5.6, 6.1 and 7.4. Selected angioedema histories, tongue or lip swelling, jaundice, renal and potassium monitoring, recorded pregnancy, cough and dizziness.|
|[Cozaar](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=9949448f-c3b9-44ee-94ed-c1aca8c90f39)|9 · 21 Jan 2026|Losartan potassium film-coated tablets. Sections 4, 5, 6.1, 7.4 and 8.8. Dual blockade, kidney function, potassium, hepatic restrictions, pregnancy and selected symptoms.|

Topiramate and aliskiren are partner terms only. The latter can trigger a diabetes contraindication check alongside lisinopril or losartan. Both still require product reconciliation. Exact ingredient matches can trigger a warning even when product identity is incomplete. Product-dependent symptom or renal interpretation needs stronger evidence. Other pairs produce an unknown finding. The application has no general therapeutic equivalence engine.

[KDIGO 2024](https://kdigo.org/wp-content/uploads/2024/03/KDIGO-2024-CKD-Guideline.pdf#page=40) practice point 2.1.3 is restricted here to **recorded CKD** and a change exceeding 20% between the last two usable eGFR results. Sections 3.6 and 3.7 provide context only. No treatment eligibility is inferred. Lab increases alone do not create drug-injury alerts. ALT, AST, bilirubin, blood pressure, creatinine, electrolytes and albuminuria series have no automatic laboratory-specific abnormality cutoffs. Staleness uses the synthetic 90-day convention. Missing, conflicting and unverified evidence suppresses dependent trends. Same-day onset or multiple courses can leave symptom timing indeterminate. Alternative documented exposures are shown without probabilities.

### Source and licensing gates

- [RxNav FAQ](https://lhncbc.nlm.nih.gov/RxNav/information/FAQs.html) covers licensing exceptions and the January 2024 interaction service withdrawal. No terminology service is required at runtime. Release cadence and rights for any specific proprietary vocabulary must be checked before import.
- [DailyMed services](https://dailymed.nlm.nih.gov/dailymed/app-support-web-services.cfm) provide metadata. Label changes are tracked by individual SPL versions. [openFDA](https://open.fda.gov/apis/drug/label/) lists weekly updates with [terms and third-party exceptions](https://open.fda.gov/terms/). Neither is used as a general interaction database.
- [Indian Pharmacopoeia Commission NFI 2026](https://ipc.gov.in/hi/mandates/nfi/release-of-national-formulary-of-india-2026.html) is a candidate local reference. No India-specific product authorization, redistribution rights or automated update agreement was verified. [DrugBank licensing](https://go.drugbank.com/pricing/) requires eligibility and permitted use to be confirmed. No commercial feed, licensed interaction dataset or refresh contract was available.
- Before changing sources, review usage rights, product identity, jurisdiction, section, date, version and contraindication context. Bump the ruleset identifier, add fixtures, obtain review and re-evaluate synthetic charts. No automatic updates or independent sign-off workflow exists.

## Implementation ledger

The broad backend run with PostgreSQL fixtures passed **531 tests, 0 failed, 26 skipped** with 41 warnings. The final authenticated selection passed **87 tests, 0 failed, 0 skipped** with 25 warnings. Do not add these overlapping counts. Broad-run skips included authenticated tests exercised separately, Linux isolation and OCR cases, POSIX FIFO, optional PyTorch and external research artifacts. One repeat encountered Windows socket exhaustion during TestClient loop creation. Reusing one session per actor fixed the repeat. Twenty in-process report reads in the last run had median 26.4 ms and nearest-rank p95 39.6 ms. This excludes network overhead.

Reproduction uses the root shell and pinned demo dependencies above. Run the modes separately. For the authenticated browser fixture use the built bundle and the default backend CORS configuration. The optional bridge test exercises the built UI in-process. The live demonstration above separately tests actual HTTP. The additional unit and integration checks cover reference rendering, validation, UI states, security and database consistency. A live measurement selector initially timed out and was fixed to use the field name before the passing rerun.

```powershell
$env:MEDTWIN_AUTH = "0"
& $python -m pytest -q backend/tests -rs --disable-warnings
$env:MEDTWIN_AUTH = "1"
$env:SAFETY_BROWSER = "1"
& $python -m pytest -q -s backend/tests/test_safety.py backend/tests/test_safety_v1.py backend/tests/test_safety_postgres.py backend/tests/test_safety_workflow.py backend/tests/test_safety_browser.py backend/tests/test_workspace.py backend/tests/test_phase20_patient_access.py backend/tests/test_phase11_workspace.py backend/tests/test_medication_reference.py
```

File paths below are relative to the repository. New files carry a plus sign. Unmarked files were extended. Tests overlap. Each stage proceeded to the next row after the targeted checks.

|Stage and status|Files|Verification and remaining scope|
|---|---|---|
|1 · References · partial|backend/app/medication_reference.py, + backend/tests/test_safety_v1.py|64 passed including prior catalog and access tests. Same GET search and reference contracts with expanded fields. Curated US subset only.|
|2 · Interaction and adverse events · partial|backend/app/safety_rules.py, backend/app/safety_fixtures.py, backend/tests/test_safety_v1.py|49 passed. Aliases, duplicate records, limited dual blockade, alternative matches, onset and stop dates. Free text and unknown pairs are unresolved.|
|3 · Organ monitoring · partial|backend/app/safety_rules.py, backend/tests/test_safety_v1.py, scripts/evaluate_renal_review.py|50 passed. Verified threshold boundaries, CKD gating, hepatic symptom and cardiovascular context. No general organ diagnosis.|
|4 · Evidence review · implemented for selected products|backend/app/medication_reference.py, frontend/app/safety-report.tsx|Clinician indication, monitoring, contraindication and dosing-section lookup. Metformin and Cozaar were checked live. No dose calculation.|
|5 · Database and API · implemented for synthetic charts|+ backend/migrations/014_safety_catalog.sql, + backend/app/refresh_safety.py, backend/app/clinical_grants.py, backend/app/safety_store.py, backend/app/safety_review.py, backend/tests/test_safety_postgres.py|8 passed initially and 9 including role tests. Upgrade replay checked on eight synthetic charts. Migration 013 compatibility and rollback tested.|
|6 · UI · implemented for scripted workflows|frontend/app/safety-report.tsx, frontend/e2e/safety.spec.ts, backend/tests/test_safety_browser.py|Next.js production build passed. Quality-aware charts, measurement form, recent history and explicit disposition. Browser component behavior exercised through the live workflow. No separate React unit runner or formal usability study.|
|7 · Security · partial|backend/tests/test_safety_workflow.py, backend/app/safety_review.py|Duplicate review writes yield one success and one conflict. Invalid transactions roll back. Update and deletion of historical reviews are rejected. Assigned reviewers, owners and cross-patient denial tested. Doctor grants need further live coverage.|
|8 · Evaluation · partial|scripts/evaluate_renal_review.py, backend/tests/test_safety_v1.py|20 fixtures and 15 selected finding families. 20 true positives, 280 true negatives, 0 false positives, 0 false negatives on presence checks. Self-authored expectations exclude generic quality gaps, alert multiplicity and clinical outcomes.|
|9 · Independent services · implemented locally|+ scripts/verify_live_safety.py|Production Next.js and FastAPI ran as distinct processes. Both restarted with new process IDs. Chromium, database, authorization and application log checks passed. Docker unavailable.|
|10 · Documentation and demos · implemented|README.md, docs/SAFETY_VERIFICATION.md, docs/RENAL_DEMO.md, docs/MEDICATION_ROADMAP.md, + docs/MEDICATION_V1.md, + docs/safety-v1/{declining,dual,allergy,symptom,missing,released}.png|Six live captures linked above. Further work requires independent review, licensed coverage and environment-specific deployment assessment.|

## Database and API changes

The [architecture and entity model](RENAL_DEMO.md) still apply. Migration 014 adds append-only medtwin_safety_sources keyed by rule version and drug ID with a composite FK to the versioned reference. It indexes course dates, symptom dates, reviewer activity and patient audit time. Run app.migrate before app.refresh_safety --synthetic-only for preexisting synthetic data. The refresh appends new findings, preserves earlier decisions and requires a new review for release. It uses migration privileges and does not change patient treatments. Missing or mismatched snapshots block report generation.

- GET /medications/search and /medications/{drug_id}/references retain clinician-only access. Match by exact supported brand or generic name. Unknown results show the coverage message. Do not submit patient identifiers in search terms.
- GET /patients/{patient_id}/safety includes trend_quality and up to 50 recent review events for clinicians. A patient receives only released alerts and no private review history.
- POST /patients/{patient_id}/safety/entries accepts medication courses, symptoms and now typed measurements. Example payload below. Use the snapshot date or earlier. A new entry requires re-review. The current dashboard has no correction or deletion control. Check the record before retrying failed requests.

```json
{"code":"uacr","value":14,"unit":"mg/g","measured":"2026-05-01","quality":"verified"}
```

- POST /patients/{patient_id}/safety/reviews requires an explicit decision, reason and expected revision. A conflict returns 409. Invalid input returns 422. Unavailable evidence returns 503. Patient-owned access and reviewer assignment are checked inside the transaction. Doctor writes also require read access, and course entries require medication management scope.
- Previous dose calculation and condition recommendation endpoints remain retired. Legacy comprehensive responses return no dosage adjustments. The seven existing disease wrappers were preserved. Sepsis and stroke remain synthetic status demonstrations.
