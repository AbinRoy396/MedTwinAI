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

## Five-batch follow-up from 1e28cdb

Batch | Implementation and evidence | Status
--- | --- | ---
1 | 37dc9e8 authenticates research encounters and persists revisions, a7c0370 connects controls and replay. 206746f tests noise-aware intervals. | Functional synthetic and scoped SQLite verification, uncertainty objective remains open
2 | c38efc3 checks served binary output contracts; 8130f90 and ee5d878 compare coronary and grouped renal/liver procedures; d880820 expands original registry provenance. | Negative development results, no new independent score
3 | 8130f90 exact tree reference explanations, 33e7b0e restricts live explanation to the served contract. | Selected families only
4 | Local regression, source checksum checks and two browser fixtures. | See test summary
5 | a04f10d demo preflight, 3d54da7 portable write-once offline utilities. | Clean native startup passed, Windows Docker absent

Current register contains all 67 items and 150 source phases, including 52 still open. Nine previously recovered rows remain credited. Two additional development phases, 4.32 and 4.37, completed their trial objectives. Scientific decisions unchanged.

Commands for portable reproduction, using existing eligible public source files and fresh destinations:

~~~powershell
python -m scripts.v5_source --archive $PublicArchive --receipt $NewReceipt --offline
python -m scripts.v5_candidate --artifact $PrivateCandidate --receipt $NewReceipt --study $Study --source $PublicSource
python -m scripts.v5_refit_check $PrivateCandidate --source $PublicSource
python -m unittest scripts.test_v5_site_transfer scripts.test_v5_grouped_stack
~~~

Read [site transfer](V5_SITE_TRANSFER.md), [grouped stack](V5_GROUPED_STACK.md), [forecast uncertainty](V5_FORECAST_ADAPTIVE.md) and [test summary](V5_TEST_RESULTS.md).

## Engineering recovery from b45bf39

- ad6e2af initializes the seven approved disease adapters on demand using per-model locks and sanitized unavailable errors. Concurrent initialization and failure recovery tested.
- 824b2f8 adds authorized journal discovery, paginated revision history, point-in-time lookup and exact revision replay when timestamps coincide. Baseline percentages and prior range evidence are displayed in the dashboard.
- 2ae99dd executes the locked synthetic conditional quantile study. No runtime promotion.
- 56e4c2d measures direct synthetic CPU concurrency. The eager arm runs first in one interpreter, so its initial cost includes first imports. Recorded Python allocation peaks exclude native memory.
- 2947e6d builds the 28-row explanation inventory and tests model 16 exact linear pixel contributions.
- d11363e and cab9526 reject duplicate JSON keys, non-finite values and coercions. Every served numeric feature schema exercised.
- Forecast dates outside the supported range withhold projections. Unrepresentable UTC timestamps are excluded before time-scoped simulation.

Two scoped partial records (5.43 and 5.45) completed with benchmark and input robustness evidence. Both grouped work items retain broader original criteria. No external dataset work was performed.

Reproduction:
~~~powershell
python -m scripts.v5_lazy_benchmark
python -m scripts.v5_forecast_cqr --out $FreshAggregate
python -m scripts.v5_pixel_explanation $ExistingPublicPneumoniaArchive --out $FreshAggregate
python -m scripts.v5_explanation_registry
python -m scripts.v5_completion
python -m scripts.v5_evidence
~~~

Use the existing tabular research environment for quantile fitting. The source archive is the previously approved exposed public PneumoniaMNIST dataset. Existing output files are not overwritten.
