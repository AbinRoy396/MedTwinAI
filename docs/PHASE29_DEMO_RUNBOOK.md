# Phase 29 local synthetic demo runbook

## Safety prerequisites

Run only against the named disposable PostgreSQL 16 target. Do not copy production credentials or patient files into
this profile. The script refuses to run without `--confirm-disposable`, exact expected database/schema arguments,
private config and storage outside the repository, loopback PostgreSQL, and distinct database logins for the four
runtime roles.

The verified paths for this run were:

- Repository: `D:\New folder\MedTwinAI` (WSL: `/mnt/d/New folder/MedTwinAI`)
- Private config: `/tmp/medtwin-phase29-config`
- Private storage: `/tmp/medtwin-phase29-private` (mode 0700)
- PostgreSQL data: `/tmp/medtwin-phase29-data`
- Database/schema: `medtwin_phase29` / `phase29_clean`
- PostgreSQL port: `55461`

Credentials and keys are intentionally not included here. Do not print or commit private config files.

## Run

From WSL Ubuntu 22.04, after confirming the isolated cluster is running and the private paths above are correct:

```bash
cd "/mnt/d/New folder/MedTwinAI"
/usr/local/share/medtwinai-phase19-ocr312/bin/python scripts/phase29_connected_demo.py \
  --config-dir /tmp/medtwin-phase29-config \
  --storage-root /tmp/medtwin-phase29-private \
  --expected-database medtwin_phase29 \
  --expected-schema phase29_clean \
  --confirm-disposable
```

Expected final marker:

```text
PHASE29_CONNECTED_DEMO: PASS; configured FastAPI app completed all stages
```

An intermediate stage failure is fatal; do not infer success from earlier `PASS` lines. Investigate only the named
disposable profile and rerun after remediation. The runner creates fresh synthetic patients and records on each run.

## Teardown

After all verification and report capture, stop only the named disposable PostgreSQL cluster. Remove only the
explicitly named test paths when no further rerun is needed: `/tmp/medtwin-phase29-data`,
`/tmp/medtwin-phase29-postgres.log`, `/tmp/medtwin-phase29-config`, `/tmp/medtwin-phase29-private`, and
`/tmp/medtwin-phase29-existing-config`. Do not remove sibling `/tmp` paths or the external
`D:\MedTwinAI-phase29\metrics` snapshots.

See the [connected workflow evidence](PHASE29_CONNECTED_DEMO.md) for observed results and
[API contract comparison](PHASE29_API_CONTRACTS.md) for the opt-in profile boundary.
