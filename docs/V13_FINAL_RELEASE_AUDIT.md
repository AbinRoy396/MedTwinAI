# Independent ECG release audit • 15 December 2026

**READY WITH LIMITATIONS for a synthetic academic demonstration**, conditional on successful checks on the final documentation revision and explicit authorization. No clinical validation is implied. Keep diagnostic classification disabled.

## Provenance

The initial clean feature/v13-ecg-analysis checkout matched 4227e06a9e596c63a2614b1ba0ff5b55cc517b34. [PR 4](https://github.com/AbinRoy396/MedTwinAI/pull/4) was open and mergeable into main at 23f54734e887dc29e18402bb441bb119d73f05b8. The three expected commits covered backend, interface and documentation. GitHub returned zero review threads, no required review decision and an unprotected base branch. No human approval is inferred. Both original [push](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49560095079) and [PR](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49560109183) checks succeeded.

Audited executable revision **28b6a0280601b25b26947aa52c7afb6399c63cf2**. Subsequent report commits are documentation only. See [checks on the PR](https://github.com/AbinRoy396/MedTwinAI/pull/4/checks) and the PR description for the final head SHA and hosted rerun links. The v1.2.0 tag object remained f0aca523805816d7623ed11612e0374fa3df0a7a. No merge, new tag or publication was performed.

## Findings and evidence

- **High, fixed** — Saturating the synthetic waveform at ±0.25 mV still produced usable measurements. Revision r2 suppresses repeated rail plateaus. Four regression cases cover both polarities at 125, 250, 360 and 500 Hz. Subtle clipping, periodic artifacts, pacing, ectopy and lead reversal can still defeat heuristics.
- **Medium, fixed** — A year-one timestamp with a positive offset could pass parsing but underflow UTC storage. Validation now rejects impossible conversions before processing.
- **High research limitation, contained** — No patient-facing model was deployed. The API returns withheld, a reason and no score. Only the offline script fits an SVC. Review of integration changes found no ECG input into forecasts, drug rules or treatment workflows.
- **Medium operational limitation** — Duplicate submissions are independent events. The malformed CSV produced no new row. Identical valid files produced distinct IDs. Check history before retrying. The UI shows a reduced, page-local trend. The method does not establish PR, QRS duration, QT or QTc.
- **Low** — Next warned about standalone packaging during local start. Both live services worked in the tested setup. Keyboard and accessible-name checks are partial. No formal screen-reader certification was performed.

## Signal and research review

A separate 65-second probe added 0.35 mV, 0.15 Hz baseline wander to synthetic lead II, encoded microvolts as CSV, and checked conversion error below 1e-7 mV. All 81 peaks were recovered at each of 125, 200, 250, 360 and 500 Hz. Maximum offsets were 8, 0, 0, 0 and 0 ms respectively. Rate was 75 bpm throughout. Forward-backward filtering limits phase delay, but edges and local extrema can move fiducials. The wide benchmark tolerance cannot validate exact timing.

Rechecked 144 SHA-256 entries against [PhysioNet MIT-BIH 1.0.0](https://physionet.org/content/mitdb/1.0.0/). Replayed both detector versions. The [source notes](https://physionet.org/files/mitdb/1.0.0/mitdbdir/intro.htm) confirm that 201 and 202 share a subject. Both stayed in training. No overlapping windows, split-spanning scaling or test-based fitting appeared in the scripts. Prior model exploration outside this code is unknown.

Of 660 held-out windows, 602 passed. Peak precision was 23,494/23,499 (99.98%). Sensitivity was 23,494/23,704 (99.11%) on accepted windows and 23,494/25,450 (92.31%) including rejected references. Classification used sustained rhythm annotations separately. On 501 accepted eligible windows accuracy was 92.42% against 72.06% majority. AFIB sensitivity was 75.71% and specificity 98.89%. Training positives came from one person, testing positives from three. Generalization remains unestablished. See [protocol, uncertainty and per-record errors](V13_ECG_EVALUATION.md).

## Security and persistence

Reviewed changed API, authorization, grants, SQL, client, scripts, tests, workflow, screenshots and docs. Anonymous history returned 401. Patient and unassigned reviewer access returned 403. A mismatched patient and analysis returned 404. Doctor scope and revocation, redacted errors, mutation audit and patient switching passed. Patient filters bind both identifiers. Upload handling uses bounded JSON, in-memory decoding, strict sample checks and no header path resolution. [Security notes](V13_ECG_SECURITY.md) cover MIME limitations, retention, storage and rate limiting. No live secret was found in the reviewed changes. The CI URL contains the local development placeholder. Live logs passed the scripted identifier, password, waveform field and traceback checks.

npm audit reported zero advisories across the frontend lockfile (142 dependencies). pip-audit 2.10.1 with `-r backend/requirements-demo.txt --no-deps --disable-pip` reported zero known vulnerabilities across 18 direct pins. Python transitive dependencies, optional research environments, images and operating systems were outside this scan. This was a scoped code and behavior audit. No comprehensive penetration test was conducted.

On isolated PostgreSQL 16.13, the unchanged v1.2 migrations produced 15 ledger entries, then 16 after upgrade and replay. Verified primary and history indexes, foreign-key rejection, atomic save and audit, and history after restart. A cold physical backup restored on port 55497 returned nine rows with the same SHA-256 of ordered ECG rows as the original on 55496 (683fe01f4c728587c67b19aa77c1bce233f0b500282b2e74b7c540c5303eaad0). This tests a same-version local restore only.

## Tests on Windows

| Run | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Initial backend | 653 | 0 | 29 |
| Revised backend | 658 | 0 | 29 |
| Revised authenticated PostgreSQL including twin regressions | 77 | 0 | 0 |
| Optional safety browser on fresh migrated database | 1 | 0 | 0 |
| Playwright patient change and denied history | 1 | 0 | 0 |

Runs overlap. Default skips comprise 11 authenticated tests and one opt-in browser check run separately, four Linux deployment checks, two OCR checks, seven offline workflow cases, two Torch modules, one isolated PDF pilot and one POSIX FIFO test. The first optional browser run returned 429 after prior suite logins. A separate migrated database passed with unchanged throttling. Full and authenticated runs produced 42 and 26 warnings respectively.

Next build, TypeScript no-emit check and scoped ESLint hooks and syntax rules on the two dashboard files passed. Live Chromium used the real API and database at [1280 px](ecg-1280.png) and [390 px](ecg-390.png). Verified login, assigned synthetic patient, 75 bpm and 800 ms, malformed file feedback, flatline suppression, paired WFDB, markers, zoom, keyboard pan, trend and persistence across restart. Patient switching and denied history were separately mocked in the browser and enforced in API tests.

[Reproduction](V13_ECG_VERIFICATION.md) · [Five- and ten-minute scripts](V13_DEMO_SCRIPT.md) · [Release checks](V13_FINAL_RELEASE_CHECKLIST.md)
