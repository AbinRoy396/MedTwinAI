# V5 execution log

Baseline 7c2673d. Both original [push](https://github.com/AbinRoy396/MedTwinAI/actions/runs/52074112464) and [PR](https://github.com/AbinRoy396/MedTwinAI/actions/runs/52074116815) checks passed. Local artifact host verified 28 originals with python -m scripts.v3_audit --originals. The normal CI summary check reads manifests only.

Commit | Change | Verification
--- | --- | ---
be41d15 | Personal baselines and scenario comparisons in the application | 38 passed, one PostgreSQL skip and TypeScript passed
5b99c22 | Reject ambiguous medication metadata | 28 passed, pinned three-forest synthetic replay
a9507db | ECG and image attribution and stress | Four synthetic tests, exposed GPU replay
d942538 | Map 150 source rows to 67 work items | Deterministic checkpoint generator
557380a | Migration 019 and durable corrections | 39 passed, two local PostgreSQL skips
008429a | Forecast stress and exact diabetes refit | Fixed seeds and digest check, 576 identical score comparisons
ed50047 | Reject inconsistent worker replies and release locks after failure | 17 passed
358648d | Cache static schemas only | 18 passed including metadata isolation

## Reproduction

Use the development ML interpreter for the first three commands and the backend environment for the remaining commands. The private refit path is an argument. Run from the repository root. Experiments emit aggregate JSON on stdout. Durations vary by host.

~~~powershell
python -m scripts.v5_medication_replay
python -m scripts.v5_refit_check $RefitPath
python -m scripts.v5_forecast_stress
$env:PYTHONPATH='backend'
python -m scripts.v5_load_check
python -m scripts.v5_completion
python -m scripts.v5_evidence
~~~

For GPU paths see [attribution replay](V5_ATTRIBUTION.md). For startup see [installation](V5_INSTALLATION.md). The owner reported 9,130 verified VinDr entries. No restricted files were opened or downloaded in this execution. The existing pneumonia gate remains 139 eligible positives.
