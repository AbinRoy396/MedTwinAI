# Phase 4 report

| Experiment | Status | Evidence |
|---|---|---|
| A Classification | PARTIALLY COMPLETED | Fixed release and new tabular models, five public disease benchmarks including image replay |
| B Ablation | PARTIALLY COMPLETED | Clean raw/calibration/selective and masked completeness/combined comparisons |
| C Missingness | PARTIALLY COMPLETED | Seeded cell masking; stale, contradictory, and group-specific tests remain |
| D Shift | PARTIALLY COMPLETED | Historical heart external sites; independent contemporary and image-domain shift unresolved |
| E Selective prediction | PARTIALLY COMPLETED | Risk-coverage, development cutoff, paired intervals, subgroup coverage |
| F Explainability | PARTIALLY COMPLETED | Removed unsupported demonstration attribution; new formal fidelity and stability experiments open |
| G Medication | PARTIALLY COMPLETED | 13 synthetic cases, zero missed or incorrect category alerts in fixtures; independent adjudication open |
| H Simulation | PARTIALLY COMPLETED | Synthetic mean-reversion consistency run and persistence comparison; independent longitudinal outcomes unavailable |
| I Workflow | PARTIALLY COMPLETED | Existing backend suite and synthetic TestClient rule cases; live browser and prediction-only workflow study open |
| J Performance | PARTIALLY COMPLETED | Artifact load and warm serial/four-worker in-process inference; API, GPU and deployment saturation open |
| K Statistics | PARTIALLY COMPLETED | Paired selective and AUROC bootstrap; intervals conditional and unadjusted |

Simulation MAE was .302 mmHg versus 16.087 for persistence against a generator sharing the simulator equation. This is a software consistency check. Load, serial and four-worker medians were 51.5, 8.75 and 41.4 ms on this host. Serial p95 was 15.0 ms and four-worker p95 66.3 ms. Timing includes public tabular explanations and excludes HTTP. Python allocation tracing excludes native process memory.
