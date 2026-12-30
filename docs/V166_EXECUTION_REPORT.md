# v1.6.6 execution record

Fetched feature/v16-independent-validation and verified [PR #8](https://github.com/AbinRoy396/MedTwinAI/pull/8), baseline ebb610a, four successful checks, 28 matching artifact digests and 11 existing recovery registry entries. No intervening work. See [all 28 original models](V166_ALL_28_MODELS.md), [recovery](V166_MODEL_RECOVERY.md), [ECG](V166_ECG_ROBUSTNESS.md), [security](V166_SECURITY_REMEDIATION.md) and [independent review](V166_CLINICAL_REVIEW_PACKAGE.md).

Use the v1.6.5 environment and prior private inputs. Keep D:/MedTwinAI-v166 outside Git. The ECG experiment also requires the privately preserved fold9.lock and fold10.lock for exact membership. Acquisition alone cannot reconstruct an availability-limited sample. Preserve archived evidence and run in a separate checkout. Use the phase19 interpreter for the ML commands.

~~~powershell
python -m scripts.v166_replay
python -m scripts.v166_fetch
python -m scripts.v166_recovery
python -m scripts.v166_ecg
uvx pip-audit -r backend/requirements.txt --disable-pip --no-deps --timeout 90 -f json -o D:/MedTwinAI-v166/audit.json
uvx pip-audit -r backend/requirements-v166.txt --disable-pip --no-deps --timeout 90 -f json -o D:/MedTwinAI-v166/overlay.json
python -m scripts.v166_report
python -m pytest backend/tests -q --disable-warnings
python -m pytest backend/tests/test_v166.py -q --disable-warnings
npm.cmd audit --prefix frontend --audit-level=high
~~~

The report also consumes after.json from the two-pin trial described in the security report. Aggregate SHA-256 checksums bind original bytes. Subject bootstraps where available and row bootstrap otherwise use 1,000 draws, seed 163. Intervals reflect the scored sample only. Backend replay had 651 passes and 119 skips before adding two new passing tests. Frontend commands in frontend were npx.cmd tsc --noEmit --incremental false, npm.cmd run build and npx.cmd playwright test e2e/ecg.spec.ts with ECG_COMPONENT_SERVER=1 and MEDTWIN_WEB_URL=http://127.0.0.1:3378. TypeScript and build passed, four browser checks passed and npm reported zero known vulnerabilities. See PR #8 for final authenticated database and workflow counts.
