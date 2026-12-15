# Independent full-test replay — execution record

Branch: `audit/independent-full-test-replay`

This branch was created to trigger GitHub Actions from a fresh checkout of the current main branch and to preserve an independent replay trail. The repository's existing `.github/workflows/ci.yml` runs a frontend production build, JSON-mode backend tests, synthetic renal and Digital Twin checks, Playwright browser tests, PostgreSQL migrations, backup/restore, and selected authenticated PostgreSQL tests.

## Important scope distinction

**This CI replay is NOT a complete independent validation of all 26 registry-listed model artifacts.** The existing workflow does not retrain every disease, ECG, medication, imaging, fusion, stroke, sepsis or offline research model and does not independently reacquire restricted datasets. A successful CI run must be labeled **SOFTWARE REGRESSION REPLAY ONLY**, not **FULL ALL-MODEL VALIDATION**.

## Completion gates

- [ ] GitHub Actions run completes and exact commit SHA/run URL is recorded.
- [ ] Extract actual pass/fail/skip counts from job logs; report skipped tests explicitly.
- [ ] Run authorized real-data scoring pipelines for all available models from a clean environment.
- [ ] Independently recalculate model metrics from held-out predictions.
- [ ] Mark absent dataset/artifact/credentials as BLOCKED, not passed.
- [ ] Reproduce medication safety and Digital Twin benchmark tables.
- [ ] Record a per-model evidence matrix with SHA-256, dataset version, execution command, metrics and validation outcome.
- [ ] Conduct patient/subject/time leakage audits.
- [ ] Open an audit PR; do not merge or publish without approval.

Tracking: https://github.com/AbinRoy396/MedTwinAI/issues/6
