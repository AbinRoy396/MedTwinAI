# Verification and reproducibility

Work on feature/v16-independent-validation in [PR #8](https://github.com/AbinRoy396/MedTwinAI/pull/8). Use the private source layout in the [v1.6.4 methods](../v164/methods.md), V165_PRIVATE outside Git and the package versions in [manifest.json](manifest.json). Reproduce in a separate output checkout to avoid altering frozen reports. Existing v1.6.3 and v1.6.4 private candidate hashes are required. No individual recordings, labels, identifiers, credentials or candidate files were added.

## Offline execution

~~~powershell
python -m scripts.v165_fetch
python -m scripts.v17_recovery
python -m scripts.v18_audit sepsis
python -m scripts.v18_audit ecg
python -m scripts.v165_registry
~~~

The primary download route initially verified 75/320. The same released PTB-XL files were obtained through the PhysioNet mirror with unchanged checksums. The acquisition command subsequently verified 320/320. For a mirror retry use the following command.

~~~powershell
python -c "from scripts.v165_fetch import main,pt;pt.BASE='https://physionet.org/files/ptb-xl/1.0.3/';main()"
~~~

## Software and supply chain

~~~powershell
python -m pytest backend/tests -q --disable-warnings
uvx ruff check ai/ecg_quality.py ai/evidence_gate.py scripts/v165*.py scripts/v17_recovery.py scripts/v18_audit.py backend/tests/test_v165.py
uvx pip-audit -r backend/requirements-demo.txt --no-deps --disable-pip
uvx pip-audit -r backend/requirements.txt --no-deps --disable-pip
npm.cmd audit --prefix frontend --audit-level=high
~~~

The backend suite had 651 passes and 119 skips. Local PostgreSQL integration was unavailable. Separately, seven opt-in checkpoint tests passed with four deselected. The ML environment initially lacked FastAPI. The successful run appended the installed matching Python 3.12 backend packages for that process only. Set MEDTWIN_RESEARCH_PHASE25_ROOT and MEDTWIN_RESEARCH_ARTIFACT_ROOT to the trusted Phase25 and Phase22 artifact directories.

~~~powershell
$env:MEDTWIN_REAL_RESEARCH_ARTIFACT_TEST="1"
python -m pytest backend/tests/test_phase26_workflows.py -k all_approved_checkpoints -q --disable-warnings
~~~

In frontend the following commands passed, including four ECG browser tests with accessible role and label selectors. This is limited accessibility coverage. No assistive-technology or clinician usability audit was performed.

~~~powershell
npx.cmd tsc --noEmit --incremental false
npm.cmd run build
$env:ECG_COMPONENT_SERVER="1"
$env:MEDTWIN_WEB_URL="http://127.0.0.1:3378"
npx.cmd playwright test e2e/ecg.spec.ts
~~~

Frontend npm audit and direct demo Python pins reported zero known issues. The optional research pins returned 208 advisory entries, including duplicates. Unique IDs per package were torch 21, Pillow 53, transformers 26, accelerate 1, sentencepiece 1, protobuf 2 and MLflow 34. This is a failed security check for that environment. It is separate from demo CI. Do not expose optional services. Isolate training dependencies, select compatible patched CPU wheels and model-library versions, retest deserialization and benchmark drift, then scan the resolved environment and image before authorization. Avoid changing frozen research versions in place. The direct-pin audit excludes transitive dependencies. A tracked-text scan for private key headers and common GitHub/AWS token patterns found zero matches. It cannot establish absence of secrets throughout history.

## CI history

[776e2c9](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49723177467) failed on migration order. [a6578be](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49723685384) applied successfully but the cascade fixture encountered an existing immutable patient audit trigger. e3d5797 separately tested direct analysis deletion and recognized only the expected audit rejection. Its [push](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49762315603) and [PR](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49762325576) workflows passed. PR results were 634 backend passes with 118 skips, seven browser passes with three skips and 107 authenticated passes with three skips. The retained transaction test ran on disposable PostgreSQL 16 using the CI psql command. No real deletion occurred. ECG interface work followed in fa54da2. Final head checks, exact workflow commands and counts are linked in PR #8 and the [workflow](../../../.github/workflows/ci.yml).
