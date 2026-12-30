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

## Local engineering cycle from 67cff04

- c0558f4 verifies approved bytes on each served use, drops stale or invalid cached adapters and returns integrity status without eager loading.
- 0ead223 exposes the exact public image attribution on the existing explanation endpoint. Seven served predictors remain covered by their original restrictions.
- 89f67c9 adds bounded vectorized tabular inference with scalar equivalence tests. d0411d3 measures resident peak memory.
- b6c675d compares multiple hypothetical slopes from a single journal revision.
- f54ae9a experiments with diabetes missingness and elastic-net regularization. Rejected.
- 0e421d6 tests mixed synthetic training families and a fresh delayed-jump family. Rejected.
- Current all-original synthetic replay produced 28 repeated probes identical to the historical aggregate arrays. The first interpreter lacked wfdb. The existing CPU research environment completed the replay.
- d124331 instruments isolated and authenticated CI tests with coverage and collects separate test execution data. A follow-up uses coverage.py native combination after the initial JSON union rejected differing line representations.
- d280f10 connects artifact availability to prediction controls.

Reconciliation credits two further scoped phase records (4.72 and 4.83). All 67 grouped items and 150 original rows are retained. Fifty grouped items remain open.

Reproduction:
~~~powershell
python -m scripts.v31_probes --out $FreshOriginalReplay
python -m scripts.v5_diabetes_missingness --out $FreshDiabetes
python -m scripts.v5_forecast_shift_mix --out $FreshForecast
python -m scripts.v5_release_batch_benchmark
python -m scripts.v5_release_batch_benchmark --memory-only
$env:CUBLAS_WORKSPACE_CONFIG=':4096:8'
python -m scripts.v5_ecg_gain --out $FreshECG
~~~

Original replay uses the CPU research interpreter with wfdb. GPU stress uses the existing CUDA interpreter and pinned exposed artifacts. Forecast and diabetes scripts use the existing public development environment. No new medical data was acquired.

## Remaining-priority recovery commits

Completed source changes c871183 (seven served adapters), d5ab2d1 (legacy withholding), b9eb431 (state-space), c0f7860 (prior stroke), 8371b48 and 1fef747 (encounter evidence), ecdfbfa and fd735fa (imaging stress and candidate), eca3074 (bounded admission), 33881af (28-row operating registry), 43e8702 (group splits), 8e88d07 (port preflight). Aggregate-only experiments are recorded under ai/evaluation/v5. Original binaries were preserved. No new clinical or independent validation evidence was claimed.

Five visible benchmark prediction panels now expose reference explanations for the latest locally submitted input only, with version/identity checks, artifact digest, signed effects and research warnings. Switching patients or conditions discards ephemeral explanation state. Historical images are represented by hashes; they are not silently reconstructed. The two synthetic-only endpoints retain their separate API contracts. The live browser suite passed nine tests including all five panel explanation requests and patient-switch isolation; three tests skipped.

Closure cycle: db22d56 prespecified studies, 62648c1 enforced original inventory and rechecked hashes, e1a6f8b measured research alternatives, 29b8a4f preserved historical evidence selection and added authenticated browser CI, 0d55f62 enforced cached contract checks and measured permutation importance. WSL test cluster remained disposable, all 59 final tests passed. See closure_checklist.json for criteria and exact next actions.

4221951 added the patient-scoped saved-prediction explanation route and historical candidate registry. Authenticated real PostgreSQL tests passed following the secure-cache header assertion correction. Optional ML fixture suite passed six tests. The earlier hosted backend and ordinary browser suites passed, but the authenticated browser had exposed the missing explanation route; latest end-to-end rerun remains pending.
