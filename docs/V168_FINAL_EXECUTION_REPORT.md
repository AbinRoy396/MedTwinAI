# v1.6.8 execution report

[28 original decisions](V168_ALL_28_MODELS.md) | [Audit](V168_VALIDATION_AUDIT.md) | [Experiments](V168_MODEL_RECOVERY.md) | [Cohorts and blockers](V168_INDEPENDENT_EVIDENCE.md)

Baseline 48cd047 on feature/v16-independent-validation. Freeze bb5987a, experiments 7bf9c08 and isolation 04700e8. 28 loaded, 21 executable, 20 usable, six with patient-separated benchmarks. Zero original passes, 14 numerical failures and 14 evidence blocks. One candidate passes the subject-separated binary ECG research screen only. No production replacement, diagnostic clearance, merge or deployment.

## Repeat offline evaluations

Use a separate checkout with the same private inputs as [v167](V167_AUDIT.md), the phase19 Python 3.12 interpreter, v166 frozen binary and original UCI cache. Keep D:/MedTwinAI-v168 outside Git. Acquisition needs network access. Do not retune or reopen these cohorts as unseen tests. The initial replay used the equivalent inline call to v163_run.run with output roots redirected outside Git. The wrapper below reproduces that call. Keep the committed lock intact when verifying confirmation.

~~~powershell
python -m scripts.v168_replay
python -m scripts.v168_provenance
python -m scripts.v168_recovery
python -m scripts.v168_thresholds
python -m scripts.v168_survey_fetch
python -m scripts.v168_stroke
python -m scripts.v168_fetch
python -m scripts.v168_ecg
python -m scripts.v168_lock
python -m scripts.v168_confirm_fetch
python -m scripts.v168_confirm
python -m scripts.v168_report
~~~

## Security and compatibility

The legacy requirements scan reported 208 advisory entries across seven distributions. The first isolated environment lacked Pydantic and then WFDB. Added both and froze the resolved Windows Python 3.12 environment. The final [59-package replay lock](../backend/requirements-v168.txt) passed uv pip check and the pinned package audit with zero skipped distributions and zero known advisories at scan time. Torch 2.15.0, torchvision 0.29.2 and Pillow 13.0.0 installed. This intentionally excludes optional NLP, tracking and full service dependencies. Existing research environments still require isolation or migration.

[Compatibility evidence](../ai/evaluation/v168/security.json) covers 28 loads, 21 prediction comparisons, zero changed decisions and five non-identical probability arrays. Maximum absolute change 1.20e-7 rounded up. No claim of binary reproducibility, transitive security for legacy requirements or full application compatibility. Roll back by switching interpreters. Never deserialize unverified external weights.

~~~powershell
uv venv --python 3.12 D:/MedTwinAI-v168/env
uv pip sync --python D:/MedTwinAI-v168/env/Scripts/python.exe backend/requirements-v168.txt
uv pip check --python D:/MedTwinAI-v168/env/Scripts/python.exe
D:/MedTwinAI-v168/env/Scripts/python.exe -m scripts.v168_replay --isolated
uvx pip-audit -r backend/requirements.txt --disable-pip --no-deps --timeout 90 -f json -o D:/MedTwinAI-v168/requirements.json
uvx pip-audit -r backend/requirements-v168.txt --disable-pip --no-deps --timeout 90 -f json -o D:/MedTwinAI-v168/lock.json
python -m scripts.v168_security
~~~

## Checks

Local application environment commands follow. The first full run saw a row 26 mismatch during concurrent decision regeneration (660 passed, one failed, 119 skipped). Rerun with fixed inputs yielded 662 passed and 119 skipped. Six focused checks passed. TypeScript, build and npm audit passed with zero known npm vulnerabilities. See [PR 8](https://github.com/AbinRoy396/MedTwinAI/pull/8) for the final push, browser, authenticated PostgreSQL, retention, migration and rollback checks.

~~~powershell
python -m pytest backend/tests/test_v168.py -q --disable-warnings
python -m pytest backend/tests -q --disable-warnings
Set-Location frontend
npx.cmd tsc --noEmit --incremental false
npm.cmd run build
npm.cmd audit --audit-level=high
~~~
