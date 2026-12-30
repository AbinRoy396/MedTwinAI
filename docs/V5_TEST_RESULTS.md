# Verification

Local Windows suite moved from 848 passed and 121 skipped at 69.1% to 864 passed, 121 skipped, 42 warnings in 77.45 seconds. Statements 6906/9848 (70.13%). Research routes 29% to 95%, drift 98%, longitudinal 94%, research state 91%, simulation 86%. [Machine receipt](../ai/evaluation/v5/test_summary.json) includes exact reasons. 88 skips need disposable PostgreSQL, others include authenticated storage, POSIX isolation, OCR, optional artifacts, PyTorch and DICOM. Docker unavailable locally.

~~~powershell
$env:MEDTWIN_STORAGE='json'
$env:MEDTWIN_STATE_FILE="$env:TEMP/fixture-$([guid]::NewGuid()).json"
python -m coverage run --source=backend/app -m pytest backend/tests -q -rs --disable-warnings
python -m coverage json
python -m scripts.v5_evidence
~~~

Coverage 7.10.7 in a separate tool directory. Optional offline replay, torch artifacts, V33, V24 and V25 transfer selections passed 41 tests. Fresh Python 3.12 demo dependencies passed pip check. Initial clean service and simulation subset passed 24 with one skip. Two native demo startup smoke runs passed. Separate runs overlap. Synthetic offline SelfTest passed. Hosted CI uses Linux Compose for migrations, authenticated tests, backup and restore and browser checks. Verify each revision separately on [PR #8](https://github.com/AbinRoy396/MedTwinAI/pull/8/checks).

## Experiment reproduction

Use a separate checkout with absent V5 output files for generation. Keep tracked receipts intact. Inspect local path constants before use. ML modules require existing approved development environments and previous inputs. Windows runs used D:/MedTwinAI-v2/env for study, candidate and temporal, D:/MedTwinAI-v21/gpu for stress. Execute python -m scripts.v5_study then scripts.v5_candidate and scripts.v5_temporal with the same module syntax. Set CUBLAS_WORKSPACE_CONFIG to :4096:8 before scripts.v5_stress. Use scripts.v5_source for the public archive. The default evidence command only checks aggregates. python -m scripts.v3_audit --originals verified 28 hashes locally.

[Hosted run at 0b01a20](https://github.com/AbinRoy396/MedTwinAI/actions/runs/51250596561) passed the application job including startup probes, migration, restore, 88 PostgreSQL checks, one isolated check, 865 backend passes with 120 skips, eight browser passes and 123 authenticated passes with three skips. Suites overlap. Both evidence jobs failed on Windows separators in Linux paths. The correction stores forward slashes and checks portability before filesystem lookup.

## Completion suite

Windows Python 3.12 with coverage 7.10.7. Same backend coverage command as above, temporary synthetic state. 908 passed, 121 skipped and 57 warnings in 85.15s. Statement coverage 7079/10030 (70.58%). Previous V5 snapshot 70.13%. Suites overlap.

Count | Local skip reason
--- | ---
88 | Requires a disposable loopback PostgreSQL 16 server (MEDTWIN_DOCUMENT_TEST_DATABASE_URL)
4 | Requires opt-in non-root Linux deployment verification with Bubblewrap and disposable PostgreSQL 16
1 | Requires authenticated PostgreSQL
3 | Authenticated PostgreSQL required
4 | Requires authenticated PostgreSQL workspace
1 | Requires non-root Linux Tesseract and PostgreSQL
3 | could not import 'torch': No module named 'torch'
7 | Requires explicit trusted artifact roots and offline ML dependencies
1 | Requires non-root POSIX with local OCR
1 | Requires opt-in non-root Linux and isolated PDF workers
1 | Requires POSIX FIFO
1 | Opt in on a migrated synthetic workspace after building Next.js
1 | Requires migrated synthetic PostgreSQL workspace
1 | Requires authenticated synthetic PostgreSQL
1 | could not import 'pydicom': No module named 'pydicom'
3 | Requires the authenticated PostgreSQL workspace

## Five-batch verification

934 passed, 121 skipped, 64 warnings in 80.76s. Statements 7176/10107 (71.00%). Same coverage command and temporary JSON fixture as earlier runs. Six synthetic split and tree explanation tests passed separately. TypeScript, production build and two twin browser fixtures passed locally. The browser fixture intercepts requests. The native clean demo with dependency preflight started and shut down.

Count | Local skip reason
--- | ---
88 | Requires a disposable loopback PostgreSQL 16 server (MEDTWIN_DOCUMENT_TEST_DATABASE_URL)
4 | Requires opt-in non-root Linux deployment verification with Bubblewrap and disposable PostgreSQL 16
1 | Requires authenticated PostgreSQL
3 | Authenticated PostgreSQL required
4 | Requires authenticated PostgreSQL workspace
1 | Requires non-root Linux Tesseract and PostgreSQL
3 | could not import 'torch': No module named 'torch'
7 | Requires explicit trusted artifact roots and offline ML dependencies
1 | Requires non-root POSIX with local OCR
1 | Requires opt-in non-root Linux and isolated PDF workers
1 | Requires POSIX FIFO
1 | Opt in on a migrated synthetic workspace after building Next.js
1 | Requires migrated synthetic PostgreSQL workspace
1 | Requires authenticated synthetic PostgreSQL
1 | could not import 'pydicom': No module named 'pydicom'
3 | Requires the authenticated PostgreSQL workspace

## Engineering recovery

Windows Python 3.12, same temporary synthetic backend coverage command. 947 passed, 121 skipped, 87 warnings in 80.66s. Statements 7299/10234 (71.32%). Additional 17 contract tests passed after the last broad-field mutation test was added. Test runs overlap. TypeScript passed and the clean native build and startup check passed. Prior hosted revision 2947e6d [push](https://github.com/AbinRoy396/MedTwinAI/actions/runs/52291137574) and [PR](https://github.com/AbinRoy396/MedTwinAI/actions/runs/52291143564) both passed with 944 backend, 88 PostgreSQL and 9 browser passes.

Local skips:


| Count | Reason |
| --- | --- |
| 88 | Requires a disposable loopback PostgreSQL 16 server (MEDTWIN_DOCUMENT_TEST_DATABASE_URL) |
| 4 | Requires opt-in non-root Linux deployment verification with Bubblewrap and disposable PostgreSQL 16 |
| 1 | Requires authenticated PostgreSQL |
| 3 | Authenticated PostgreSQL required |
| 4 | Requires authenticated PostgreSQL workspace |
| 1 | Requires non-root Linux Tesseract and PostgreSQL |
| 3 | could not import 'torch': No module named 'torch' |
| 7 | Requires explicit trusted artifact roots and offline ML dependencies |
| 1 | Requires non-root POSIX with local OCR |
| 1 | Requires opt-in non-root Linux and isolated PDF workers |
| 1 | Requires POSIX FIFO |
| 1 | Opt in on a migrated synthetic workspace after building Next.js |
| 1 | Requires migrated synthetic PostgreSQL workspace |
| 1 | Requires authenticated synthetic PostgreSQL |
| 1 | could not import 'pydicom': No module named 'pydicom' |
| 3 | Requires the authenticated PostgreSQL workspace |

## Local engineering verification after 67cff04

Windows synthetic suite 960 passed, 121 skipped, 88 warnings in 84.94s. 7326/10260 statements (71.40%). Previous local 71.32%. Additional focused 12 lazy, batch and pixel explanation tests passed after the guard change and 30 journal tests passed after the exact comparison regression. Runs overlap. Native demo health and TypeScript checked. Per-file coverage and skip reasons are in test_summary.json.

Module | Coverage
--- | ---
twin_journal_api.py | 97.39%
twin_replay.py | 90.97%
twin_forecast.py | 94.64%
twin_multidisease.py | 94.92%
twin_simulation.py | 89.04%
strict_model_route.py | 100.00%

Local PostgreSQL services unavailable. CI now measures statement coverage across ordinary, authenticated and isolated PostgreSQL suites. Coverage.py is pinned in a CI-only derivative of the demo image. The initial JSON union rejected mismatched executed-line representations in clinical_api_adapter.py despite every test passing. The corrected script combines raw coverage.py databases in the same container source tree and generates one native statement report. It checks input existence, uniqueness and nonempty execution data. Test execution and no-skip assertions are retained. The resulting report is an Actions artifact. Combined coverage is separate from local Windows coverage.

The initial instrumented [push](https://github.com/AbinRoy396/MedTwinAI/actions/runs/52297112274) and [PR](https://github.com/AbinRoy396/MedTwinAI/actions/runs/52297118386) runs passed application checks (961 backend, 88 PostgreSQL, 123 authenticated, nine browser passes) but failed at JSON aggregation. The native combination fix passed four focused coverage tests locally.

## Remaining-priority recovery

Windows synthetic backend: 972 passed, 121 skipped, 91 warnings in 98.28 seconds. Coverage 7393/10293 (71.83%). Command: coverage run --source=backend/app -m pytest backend/tests -q -rs. Per-file statement coverage and skip reasons are recorded in test_summary.json. The clean Python 3.12 environment installation from backend/requirements-v5-windows.txt and pip check succeeded; npm ci completed. Intermediate PR workflow for 33881af passed (run 52369697287).

The clean Windows build and native startup passed with a fresh Python 3.12 environment and npm ci. The full local Playwright run passed nine tests, with three skipped (authenticated or opt-in workspace fixtures). The evidence inventory mock and live five-model explanation workflow passed. Production Next.js type verification and build passed. All 28 pinned original artifact digests were rechecked byte-for-byte, including seven authorized pre-existing off-repository research model binaries and two JSON parameter artifacts. No restricted dataset was read. Intermediate push [52369692038](https://github.com/AbinRoy396/MedTwinAI/actions/runs/52369692038) and PR [52369697287](https://github.com/AbinRoy396/MedTwinAI/actions/runs/52369697287) passed. PR observed 970 backend, 88 isolated PostgreSQL, 123 authenticated, nine browser passes; combined 9335/10293 (90.69%).

## Local engineering closure cycle

Initial Windows backend run 987 passed, one failed and 121 skipped in 641.75s. The failure was the compatibility verifier's error classification, corrected with 48 focused tests passing (91.63s). Hosted verification at 0d55f62 exposed read-only reference accessor compatibility and exact BLAS floating-point comparison issues; corrections retain defensive copying and the established 1e-10 numerical tolerance. Fresh production frontend build passed. Historical evidence browser regression passed in 45.9s. All 28 artifact digests matched.

WSL Ubuntu 22.04 non-root isolated PostgreSQL 16.16 with Python 3.12.16: initial home-runtime sandbox refusal and missing tesserocr binding corrected without relaxing sandbox policy. Final run of scripts/v5_wsl_checks.sh passed 13 document/OCR/sandbox tests (95.53s) plus 46 authenticated/replay tests (109.55s), zero skips. Windows Docker Desktop and a second GPU remain unavailable.

Hosted 51b1c79 backend, PostgreSQL, ordinary browser and backup/restore checks passed (989 backend, 120 skipped; 88 isolated plus one separate writer; 123 authenticated, three skipped; nine browser; coverage 9337/10296, 90.6857%). The new authenticated browser exposed unscoped explanation denial. Commit 4221951 added patient-scoped saved-input explanation; local API tests passed two, then WSL authenticated regression passed 46 with no skips (56.93s), after accepting the middleware's secure no-store header. The second Windows full run started before the accessor fix and had two failures (986 passed, 121 skipped); the accessor and an intermittent parser timeout passed affected reruns. Optional ML fixture testing on the existing RTX 4050 environment passed six tests in 33.45s using torch 2.14.1+cu130, an explicit test dependency overlay and wfdb 4.2.0. No second GPU available.

Windows full verified run passed 989 tests with 121 skips in 227.97 seconds and 7413/10321 statements (71.82%). The isolated native demo browser rerun passed in 22.1 seconds. WSL authenticated tests passed 46 with zero skips after the final authorization assertions. Runtime tests passed 26 plus one dedicated manifest mutation test. Both workflows for 21cfcb4 passed nine ordinary and two authenticated browser workflows, 990 backend tests, 88 PostgreSQL isolation tests plus a separate writer test, and 123 authenticated tests. Coverage was 9358/10321 statements (90.67%). The measured result precedes the additional explanation rejection coverage.

Strict closure focused suite passed 79 tests in 36.69 seconds. WSL PostgreSQL authenticated, replay and migration checks passed 47 tests in 30.24 seconds with zero skips. The full hosted regression is tracked on PR #8. Installations from earlier verified cycles remain recorded above.

Strict checkpoint 542884f passed both hosted triggers. Each ran 994 backend tests (120 skips), 88 isolated PostgreSQL tests plus one writer regression, 123 authenticated tests (three skips), nine general browser workflows and two authenticated browser workflows. The authenticated clinician workflow replayed the same historical fingerprint after backend recreation. Combined statement coverage 9405/10364 (90.75%). Windows 993 passed, 121 skipped, 94 warnings in 192.27 seconds, 7459/10364 statements (71.97%). Seven optional ML and encoder tests passed in 14.77 seconds. The earlier malformed-output fixture modeled a placeholder estimator without the fitted preprocessing interface. Updating it to inject the same invalid probability into the pinned estimator preserved the intended rejection assertion. [Push](https://github.com/AbinRoy396/MedTwinAI/actions/runs/52504496696) ? [PR](https://github.com/AbinRoy396/MedTwinAI/actions/runs/52504503640).

Six focused development partition, grouped split and exposure checks passed at the next checkpoint. The new audit distinguishes canonical subject and encounter identities, per-acquisition content digests, availability time and optional chronological separation. It returns counts and missingness only. Near-duplicate and alias resolution remain open.

V5 requirement 4.67 closure on Windows: `PYTHONPATH=backend;D:/MedTwinAI-v5/test-tools;. .venv/Scripts/python.exe -m coverage run --data-file=D:/MedTwinAI-v5/v5-tracking-coverage --source=backend/app -m pytest backend/tests -q -rs --tb=short` passed 996 tests, skipped 121 environment-dependent tests, and emitted 94 warnings in 97.58 seconds. `coverage json` reported 7459/10364 backend statements, 71.9703%. Focused synthetic refit, relocated replay and exclusive-write tests passed 7 with 3 warnings in 4.67 seconds. The hosted combined coverage and PostgreSQL/browser gates still require the new push and PR runs; the previous 90.75% result belongs to commit 4a2b846. No patient dataset was used in the new experiment tracking test.

The first hosted PR run for 4.67 failed one synthetic experiment test because the container has no Git executable, so it could not obtain a source commit. It observed 996 backend passes and 120 skips. Commit 455d48d passes the checked-out workflow SHA into that test process, validates the 40-character commit identity and retains source-file digest checks. The corrective focused suite passed 36 tests, including the container identity test.

V5 requirement 4.49 closure on Windows: `PYTHONPATH=backend;D:/MedTwinAI-v5/test-tools;. .venv/Scripts/python.exe -m coverage run --data-file=D:/MedTwinAI-v5/v5-encoder-coverage --source=backend/app -m pytest backend/tests -q --disable-warnings --tb=short` passed 997 tests, skipped 121, with 100 warnings in 84.09 seconds. Backend coverage was 7517/10425 statements (72.1055%). The final targeted synthetic encoder and SQLite journal suite passed 36 tests with 88 warnings in 7.65 seconds after adding the same-day ambiguity assertion. Hosted PostgreSQL, browser and combined coverage results are pending the next push.

The acquisition alias and similarity-screening update passed `PYTHONPATH=backend;. .venv/Scripts/python.exe -m pytest backend/tests/test_v5_partition_audit.py -q --disable-warnings --tb=short`: 2 passed, 2 warnings in 0.30 seconds. This is infrastructure evidence only. Historical patient independence and original 4.16/4.17 acceptance remain partial pending the specific identifiers and adapter contracts in V5_ACQUISITION_AUDIT.md.

The historical protocol audit ran `python -m scripts.v5_candidate_registry`, `python -m scripts.v5_protocol_audit` and `python -m scripts.v5_evidence` against tracked aggregate receipts. The matrix reported 28 pinned originals, 28 indexed candidates, 13 previously verified candidate digests and 11 previously replayed synthetic contracts; no binary or restricted dataset was opened during this cycle. `PYTHONPATH=backend;. .venv/Scripts/python.exe -m pytest backend/tests/test_v4_research.py backend/tests/test_v5_release_contracts.py backend/tests/test_v5_protocol_audit.py -q --disable-warnings --tb=short` passed 22 tests with 26 warnings in 4.99 seconds. Hosted checks for this commit are pending.

Private candidate staging and runtime regression on Windows used `PYTHONPATH=backend;. .venv/Scripts/python.exe -m pytest backend/tests/test_v5_candidate_stage.py backend/tests/test_v5_served_contracts.py backend/tests/test_v5_lazy_models.py backend/tests/test_v5_offline_paths.py backend/tests/test_v5_experiment.py -q --disable-warnings --tb=short`: 36 passed, 28 warnings in 8.41 seconds. Synthetic binary selection, missing/corrupt artifact rejection, explicit rollback and registry integrity were observed. Cross-platform hosted checks remain pending the push of 854585b. The candidate stage never served a model.

The experimental journal representation endpoint was missing from the clinician allowlist. The route is now explicitly read-scoped. The mounted experimental-route inventory and a synthetic stalled-worker contention/timeout/recovery regression passed in a focused 50-test run with 87 warnings in 5.73 seconds. The full Windows JSON-storage backend run (`MEDTWIN_AUTH=0; MEDTWIN_LOCAL_DEVELOPMENT=1; PYTHONPATH=.;backend; .venv/Scripts/python.exe -m pytest backend/tests -q --disable-warnings --tb=short`) passed 1006 tests, skipped 122 authenticated or environment-dependent cases, and emitted 104 warnings in 47.71 seconds. The new authenticated PostgreSQL representation isolation assertion is pending hosted CI; local port 5432 was unavailable. Broader workspace route and fault-injection coverage remains partial.

A further mounted-route check exercised unauthenticated authorization on every current patient-scoped method without connecting to PostgreSQL; it passed with one test and 32 deselections in 10.38 seconds. The focused replay/service suite then passed 51 tests with 87 warnings in 8.36 seconds. This checks session rejection for every mounted patient route, not assigned-patient access for all roles.

The same mounted-route fixture was extended to a synthetic researcher principal. Every patient-scoped route denied that role with HTTP 403; the focused test passed with 32 deselections and 26 warnings in 10.81 seconds. Assigned clinician and doctor permissions still require the hosted authenticated database suite.

Final head `faab57d` passed both hosted [push](https://github.com/AbinRoy396/MedTwinAI/actions/runs/52838709467) and [PR](https://github.com/AbinRoy396/MedTwinAI/actions/runs/52838717083) workflows. The PR observed 1009 backend passes with 120 skips, 88 isolated PostgreSQL passes plus one concurrent-writer regression, 123 authenticated workspace passes with three skips, nine ordinary and two authenticated Playwright passes. Combined statement coverage was 9463/10425 (90.77%). The new representation authorization assertion passed in the authenticated suite. This verifies the mounted patient route fix and known role boundaries; broader route-specific fault and scope coverage remains partial.

The final-six API audit found that the read-only digital-twin export required `clinical_records:amend`. It now requires `records:read`. The synthetic role matrix covers administrator, assigned and unassigned clinician, doctor with and without the required scope, patient, researcher and signed-out cases across seven saved research routes. Seven matrix tests passed on Windows. The disposable WSL PostgreSQL authenticated suite passed 49 tests with zero skips after adding doctor read, cross-patient denial, grant revocation and expiry checks for historical encounter views and export. Saved-prediction explanation remains unavailable to doctors because no grant scope is defined for that route.

The expanded final-six policy sweep covered all mounted routes for signed-out behavior, all patient-scoped clinician grant entries, and all optional document-route policy entries. The real ASGI sweep returned 401 or, for malformed non-GET requests validated before auth, 422; no private route succeeded. Windows focused service, journal, grant and policy suite passed 120 tests with one authenticated-only skip and 87 warnings in 6.73 seconds. A fresh disposable WSL PostgreSQL run passed 49 authenticated tests with zero skips in 22.63 seconds after adding clinician assignment restoration, historical representation and logout checks. The original API engineering phases are closed in the checkpoint; hosted verification for the newest route sweep is pending.

The generic training contract and existing experiment, candidate-stage and acquisition audit suites passed 12 Windows synthetic tests with four warnings in 6.91 seconds. Synthetic original IDs 19 and 28 were fitted only to validate the reusable interface. Overlap, alias, near-duplicate, altered evaluation, corrupted binary, incompatible dependency, private stage and relocation checks passed. No real cohort, independent evaluation or clinical candidate promotion occurred.

After the training implementation, the full Windows JSON-storage backend suite (`MEDTWIN_AUTH=0; MEDTWIN_LOCAL_DEVELOPMENT=1; PYTHONPATH=.;backend; .venv/Scripts/python.exe -m pytest backend/tests -q --disable-warnings --tb=short`) passed 1079 tests, skipped 122 authenticated/environment cases and emitted 104 warnings in 52.88 seconds. The separate disposable WSL authenticated suite above remains the current local PostgreSQL result. Hosted coverage for the training code is pending its push and PR runs.

The metadata-only V5 consistency gate ran `python -m scripts.v5_consistency` and reported 28 originals, 28 candidate entries, 30 closed/37 open groups and unchanged 14 FAIL/14 BLOCKED independent classifications. `backend/tests/test_v5_consistency.py` passed nine checks with two warnings in 0.26 seconds, including changed digest, activation, missing-reference and unsupported-completion fixtures. The gate reads no model binary or patient row.
