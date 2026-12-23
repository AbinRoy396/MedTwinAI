# v1.6.9 execution report

[Validation audit](V169_VALIDATION_AUDIT.md) · [28 records](V169_ALL_28_MODELS.md) · [Experiments](V169_MODEL_RECOVERY.md) · [External ECG](V169_ECG_EXTERNAL_VALIDATION.md) · [Source access](V169_INDEPENDENT_EVIDENCE.md)

Working branch feature/v16-independent-validation started at db17180. No runtime or original binary changes. Experimental models, per-record predictions and raw files stay outside source control. The v168 binary ECG candidate remains confined to research. No new independent acceptance. Deployment remains unauthorized.

## Reproduction

Run in a separate checkout with the original private v168 inputs, cached UCI sources, PTB-XL development files and confirmation membership, and D:/MedTwinAI-v169 as private output. Use the v169 environment interpreter for ML. Preserve original snapshots. Do not evaluate changed inputs under the same cohort identity. Source acquisition requires network access. The first replay executed equivalent inline assignments to scripts.v163_run before the verification wrapper was written.

~~~powershell
uv venv --python 3.12 D:/MedTwinAI-v169/env
uv pip sync --python D:/MedTwinAI-v169/env/Scripts/python.exe backend/requirements-v168.txt
uv pip check --python D:/MedTwinAI-v169/env/Scripts/python.exe
uvx pip-audit -r backend/requirements-v168.txt --disable-pip --no-deps --timeout 90 -f json -o D:/MedTwinAI-v169/requirements-v168.json
uvx pip-audit -r backend/requirements.txt --disable-pip --no-deps --timeout 90 -f json -o D:/MedTwinAI-v169/requirements.json
python -m scripts.v169_verify --replay
python -m scripts.v169_integrity
python -m scripts.v169_sources
python -m scripts.v169_recovery
python -m scripts.v169_heart
python -m scripts.v169_profiles
python -m scripts.v169_cxr
python -m scripts.v169_sepsis
python -m scripts.v169_operating
python -m scripts.v169_survey_fetch
python -m scripts.v169_stroke
python -m scripts.v169_fetch
python -m scripts.v169_replication
python -m scripts.v169_ecg
python -m scripts.v169_report
~~~

## Security scope

[Windows replay](../ai/evaluation/v169/environment.json) Windows Python 3.12.10, 59 locked packages, 28 loads and 21 prediction arrays with zero changed decisions. Maximum absolute probability shift 2.23e-16 rounded up. The Windows advisory scan covered all 59 with zero known findings. Legacy direct pins still have 208 advisory entries. This count includes overlaps. No claim about legacy transitive dependencies or optional service components.

Ubuntu 22.04 under WSL on x86-64 used CPython 3.12.16. Initial shell quoting broke a one-line import after the first successful dependency check. Recreated the environment from cached wheels in a persistent home directory and used the integrity module instead. All 28 loaded and four kidney and liver predictions reproduced their confusion counts. [Linux audit](../ai/evaluation/v169/linux_audit.json) found no advisories in 57 checked packages. PyPI skipped torch 2.15.0+cpu and torchvision 0.29.2+cpu. Base versions were scanned separately on Windows. No claim of complete Linux coverage or macOS support.

~~~bash
d=$HOME/.local/share/medtwin169
uv venv "$d/env" --python 3.12
uv pip sync --python "$d/env/bin/python" --torch-backend cpu backend/requirements-v168.txt
uv pip check --python "$d/env/bin/python"
V163_PARENT=/mnt/d "$d/env/bin/python" -m scripts.v169_integrity
uv pip freeze --python "$d/env/bin/python" > /mnt/d/MedTwinAI-v169/linux_freeze.txt
~~~

The Linux freeze was audited with the same pip-audit flags against D:/MedTwinAI-v169/linux_freeze.txt. Distribution RECORD hashes and checks of hash-bearing installed files are local integrity evidence, not independent wheel signatures. Use a private isolated interpreter for offline trusted checkpoints. Keep the legacy environment off service networks, reject unverified weights and migrate only after dependency checks, replay comparison and independent review. Roll back by restoring the prior isolated interpreter and immutable model set. Do not enable clinical functionality.

## Regression checks

Windows baseline six passed. v169 focused tests five passed. Full local backend 667 passed, zero failed, 119 skipped. TypeScript, production build and frontend audit passed with zero reported npm vulnerabilities. See [PR 8](https://github.com/AbinRoy396/MedTwinAI/pull/8) for final branch-specific CI run links, Playwright, authenticated database, migration, retention and rollback results.

~~~powershell
python -m pytest backend/tests/test_v168.py -q --disable-warnings
python -m pytest backend/tests/test_v169.py -q --disable-warnings
python -m pytest backend/tests -q --disable-warnings
Set-Location frontend
npx.cmd tsc --noEmit --incremental false
npm.cmd run build
npm.cmd audit --audit-level=high
~~~

Installed SHA-256 file checks matched for 26,097 entries on [Windows](../ai/evaluation/v169/integrity_Windows.json) and 26,090 on [Linux](../ai/evaluation/v169/integrity_Linux.json). Both systems loaded all 28 and matched all four smoke-test confusion matrices. CPU-specific Linux build suffixes remain outside the exact PyPI advisory lookup.
