# Synthetic renal review demonstration

See the [v1.1 academic release report](V11_VERIFICATION.md) for the ten-product catalog, verified workflows, screenshots and remaining limits. Earlier counts describe historical versions.

[Current live examples, catalog, API changes and installation checks](MEDICATION_V1.md) supersede the earlier screenshots. Existing synthetic installations must run `python -m app.refresh_safety --synthetic-only` after migrating through 014. Old reviews remain historical and require fresh review for the new evidence bundle.

For academic evaluation only. Use fictional data and dedicated accounts. No diagnosis, prescription, treatment approval, causal inference or clinical validation. The report represents a dated record. It cannot simulate a person's physiology.

## Start an isolated workspace

Use PostgreSQL 16 and Python 3.12 with the demo dependencies, or the existing Compose stack. Docker is optional. Do not point tests at an existing patient database. Use the same hostname in the browser and API configuration. Keep authentication enabled. The API requires a cookie session and grants or assignments. Keep secure cookies enabled and use localhost for this local example. Use HTTPS beyond loopback.

### Windows with existing PostgreSQL 16

Start in the repository root. Set DATABASE_URL in the shell or a secret manager to a SQLAlchemy postgresql+psycopg URL for an empty, disposable database. Do not commit the URL. The migration account must be able to create tables and functions.

```powershell
py -3.12 -m venv .venv-demo
$python = ".\.venv-demo\Scripts\python.exe"
& $python -m pip install -r backend/requirements-demo.txt
$env:PYTHONPATH = ".;backend"
$env:MEDTWIN_AUTH = "1"
$env:MEDTWIN_STORAGE = "postgres"
$env:MEDTWIN_LOCAL_DEVELOPMENT = "0"
& $python -m app.migrate
& $python -m app.create_account demo-safety clinician_reviewer
& $python -m app.create_account demo-owner patient
& $python -m app.seed_safety demo-safety demo-owner --scenario declining
& $python -m app.serve --check
& $python -m app.serve
```

Choose separate strong passwords at the interactive prompts. The CLI creates a fresh synthetic profile, one owner link, one explicit reviewer assignment, a dated chart, the curated reference and pending findings in one transaction. Each owner can have only one chart. Use fresh accounts for new scenarios. Never use this provisioning command to grant access to an existing chart.

In a second terminal use Node 22 and the checked-in lockfile. Check local frontend environment overrides first.

```powershell
Set-Location frontend
$env:NEXT_PUBLIC_API_URL = "http://localhost:8000"
npm.cmd ci
npm.cmd run build
npm.cmd run start -- --hostname 127.0.0.1
```

Open [the dashboard](http://localhost:3000). Inspect [FastAPI contracts](http://localhost:8000/docs). Keep medication searches free of patient information. Disable access logging of URLs and request bodies in any proxy. The academic server starts with access logging disabled.

### Compose alternative

Follow the root README to configure .env with a fresh password and matching DATABASE_URL, build the backend, migrate and start all three services. Run these once in the root after startup.

```powershell
docker compose exec backend python -m app.create_account demo-safety clinician_reviewer
docker compose exec backend python -m app.create_account demo-owner patient
docker compose exec backend python -m app.seed_safety demo-safety demo-owner --scenario declining
```

Local Compose uses a shared database credential. It is unsuitable for clinical deployment. The role-specific grants in backend/app/clinical_grants.py belong to the separate hardening profile. Keep migration and provisioning credentials out of any deployed application. Docker installation and a clean image build remain unverified here.

## Demonstrate

[Clinician screenshot](safety-demo/clinician.png) · [Mobile patient screenshot](safety-demo/patient.png). The captures show two stages of the same scenario. The automated browser setup adds a synthetic diabetes prediction. The CLI alone starts with no prediction history.

1. Sign in as demo-safety. Select the synthetic declining case dated 2 May 2026. Its fixed date is the analysis cutoff. Dates after it are rejected.
2. Expand eGFR to inspect the two synthetic results, 65 and 39 mL/min/1.73 m². Inspect creatinine, liver enzymes and blood pressure. The UACR gap must remain visible.
3. Read the renal review alongside the metformin course and the diarrhea report. A documented effect with compatible timing is a possible event. Other illnesses or exposures still need assessment. There is no conclusion about medication-induced kidney damage.
4. Look up metformin. Check the product, jurisdiction, label version and linked dosing sections. Read the KDIGO category context. The diabetes history alone cannot establish CKD or treatment eligibility.
5. Optional demonstrations before reviewing the chart include adding a synthetic topiramate course to see the interaction and incomplete product coverage, or recording nausea dated 25 April 2026. New evidence changes the snapshot and requires fresh review. Entries are append-only and there is no automatic merging of independent legacy medication lists.
6. Enter a fictional reason and choose **Reviewed · share with patient** on a finding. The review records the authenticated actor and time. The other dispositions retain the finding for clinicians. Save and print the report from the browser. Printing may include clinician notes in the clinician view. Use the patient view for patient-facing output.
7. Sign out, then sign in as demo-owner. Check the profile, trends, history and released finding. Private reviewer notes and editing controls should be absent. Refresh after any later changes.
8. In the synthetic database verify audit events without retrieving private reasons.

```sql
SELECT action, status, count(*)
FROM medtwin_access_audit
WHERE action LIKE '%/safety%'
GROUP BY action, status;
```

Other fixture names are stable, allergy, interaction, symptom, duplicate, missing, conflict, liver, review, unknown, stale, urgent, dual, angioedema, hepatic, cardiac, postcourse, ambiguous and ckd. All data in backend/app/safety_fixtures.py are authored for tests. There is no imported patient cohort. The synthetic chart never silently replaces clinical laboratory events or claims a complete medication reconciliation.

## API and architecture

```mermaid
flowchart LR
  UI[Next.js dashboard] --> Auth[FastAPI session and patient access]
  Auth --> Snapshot[PostgreSQL synthetic snapshot]
  Snapshot --> Rules[Deterministic rules]
  Ref[Versioned label] --> Rules
  Rules --> Findings[Pending findings]
  Findings --> Review[Clinician review and audit]
  Review --> Shared[Released patient report]
  ML[Existing prediction APIs] --> History[Prediction history]
  History --> Snapshot
```

|Method and path|Contract|
|---|---|
|GET /medications/scope|Clinician-only research restrictions|
|GET /medications/search?q=metformin|Exact normalized aliases only. No match gives an empty list|
|GET /medications/{drug_id}/references|US SPL set ID. Version, section references, documented effects and review status|
|GET /patients/{patient_id}/safety|Authorized chart, trend observations, prediction history and role-filtered findings. Missing synthetic chart returns 404|
|POST /patients/{patient_id}/safety/entries|Clinician submits recorded_name with optional strength, formulation, route, schedule, started, stopped or symptom with optional onset_day. Dates are ISO days. Returns recomputed report|
|POST /patients/{patient_id}/safety/reviews|Clinician submits alert_id, revision, decision and nonblank reason. Valid decisions are reviewed, acknowledged, further_assessment and dismissed. Stale writes return 409|
|GET /patients/{patient_id}/medication-history|Existing medical history stream. The new synthetic courses are in the safety report|
|POST /drugs/dosage/adjust and GET /drugs/conditions/{condition}/recommendations|Retired with 410 after authorization. Some roles receive 403 before routing|

The two aggregate legacy drug checks no longer return dose adjustments. Raw drug detail and lookup return empty dosing arrays. Legacy uncurated catalog results are outside the new evidence workflow. Never treat them as validated source-linked facts. Local auth bypass cannot open the new reference or chart routes. Missing sign-in gives 401, denied access gives 403 or a concealed 404, invalid inputs give 422. Never retry a timed-out course submission blindly. Inspect the current chart for a previous write.

### Storage

Table names below omit the medtwin_ prefix. Migration 013 uses existing patients, users, predictions and access_audit. Synthetic laboratory series live in patient_observations. Clinical lab events and provenance remain separate.

```mermaid
erDiagram
  patients ||--o| safety_charts : has
  patients ||--o{ predictions : retains
  patients ||--o{ access_audit : logs
  safety_charts ||--o{ patient_conditions : has
  safety_charts ||--o{ patient_allergies : has
  safety_charts ||--o{ patient_medications : records
  safety_charts ||--o{ patient_symptoms : records
  safety_charts ||--o{ patient_observations : measures
  medications o|--o{ patient_medications : resolves
  medications ||--o{ medication_ingredients : contains
  medications ||--o{ medication_references : documents
  medication_references ||--o{ clinical_rule_versions : supports
  clinical_rule_versions ||--o{ drug_interaction_rules : identifies
  clinical_rule_versions ||--o{ adverse_effect_references : identifies
  clinical_rule_versions ||--o{ medication_safety_alerts : explains
  safety_charts ||--o{ medication_safety_alerts : triggers
  medication_safety_alerts ||--o{ clinician_reviews : receives
  users ||--o{ clinician_reviews : records
```

The application rechecks the session and assignment or grant within the patient transaction. A chart hash, rule version and finding key identify a snapshot. Reviews use a patient-scoped foreign key and sequential revisions. Updates and deletes of findings and reviews are rejected. Successful clinician writes and their audit records share a transaction. The application enforces patient scope. Database row-level security is not provided.

## Evidence register and update procedure

- [DailyMed US SPL](https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?setid=ed6e6f87-ddd7-4c9d-a263-47154d3a9478) version 103, published 3 December 2026, retrieved 14 December 2026. See sections 2.1, 2.4, 2.5, 3, 4, 5.1, 6.1, 7 and 8.7. Only selected immediate-release metformin data were transcribed. Topiramate is an interaction partner referenced by this label. Its own product monograph is unavailable here. No brand substitutions, combination inference or unsourced severity grades.
- [KDIGO 2024 CKD guideline](https://kdigo.org/wp-content/uploads/2024/03/KDIGO-2024-CKD-Guideline.pdf) recommendations 3.6.3 and 3.7.1 and practice point 3.6.2 support clinician education on treatment categories. No individualized dose calculator. Verify the current guideline and product labeling before considering applicability.
- [RxNav terms](https://lhncbc.nlm.nih.gov/RxNav/TermsofService.html) and [FAQ](https://lhncbc.nlm.nih.gov/RxNav/information/FAQs.html) describe terminology API access, proprietary content and UMLS restrictions. The interaction service ended in January 2024. No live RxNorm mapping is active.
- [DailyMed web services](https://dailymed.nlm.nih.gov/dailymed/app-support-web-services.cfm) expose label metadata. [openFDA labeling](https://open.fda.gov/apis/drug/label/) lists weekly updates. [openFDA terms](https://open.fda.gov/terms/) describe CC0 and exceptions for third-party materials. Check rights per artifact. No automatic harvesting or redistribution of full labels.
- [Indian Pharmacopoeia Commission National Formulary](https://ipc.gov.in/mandates/nfi/about-nfi.html) is a candidate local reference. Indian product approval, edition-specific permissions, update cadence and independent clinical review are unresolved. Do not infer Indian prescribing authority from US labeling.

For an update, compare the set ID, version history, jurisdiction, changed sections, formulation and source rights. Record retrieval and reviewer dates separately. Use a new rule identifier for any changed logic or evidence. Insert new rows and preserve prior alerts. Rerun boundary, conflict, negative, access and replay tests. Reassess affected charts before publishing new findings. Current ingestion is manual. There is no automatic refresh, expiry enforcement or clinical sign-off system.
