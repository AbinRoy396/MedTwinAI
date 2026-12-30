# Final implementation and validation audit • 15 December 2026

**READY WITH LIMITATIONS** for supervised statistical demonstrations on fictional charts. No clinical deployment, triage or prescribing. Final head SHA, CI links and hosted test totals are recorded in the PR description to avoid a self-referential commit hash. [Implementation CI](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49612087380) succeeded. Require successful checks on the final head and explicit approval before publication.

## Evidence and review

1. **Sources and purpose.** The two statistical models used the official public datasets in [governance](V15_DATASET_GOVERNANCE.md). File hashes and versions are recorded. No credentialed source or clinical microdata were added to the repository. The classifications concern self-reported history and a shifted ICU research label. They cannot serve as diagnoses, individual forecasts or evidence of therapeutic benefit.
2. **Separation and chronology.** A single respondent or released ICU file contributes one row. Frozen partitions are disjoint on those keys. The new ICU sample excluded the Phase 25 subset. Tests changed later vitals and labels without changing earlier features. Inputs contain no labels, future values, later treatments or patient identifiers. Missing values remain explicit. Cross-institution identity linkage is unverified. See [quality checks](V15_DATA_QUALITY_AND_LEAKAGE.md).
3. **Selection and verification.** Preprocessing used training observations only. Validation log loss and balanced accuracy selected C and threshold respectively. The locked test scored once for performance, without subsequent tuning. A development-only repeat fit produced byte-identical seals for both models. The [second scoring pass](V15_INDEPENDENT_VALIDATION.md) checked 2,422 held-out predictions, operating points, matrices, calibration and intervals. No numeric mismatch remained. Recalculation shares a cohort loader. No independent institution or clinician adjudicated outcomes.
4. **Errors and limitations.** Stroke scored 36 true positives, 407 false positives, 10 misses and 656 true negatives. ICU scored 3 true positives, 237 false positives, 4 misses and 1,069 true negatives. Both majority comparators had higher raw accuracy. The [stroke](V15_STROKE_EVALUATION.md) and [ICU](V15_SEPSIS_EVALUATION.md) reports distinguish training, validation and held-out results. Few events, sampling bias and wide uncertainty preclude clinical use. Hospital B is a site holdout within a shared release. No separate prospective or temporal validation was established.
5. **Software controls.** Independently rechecked the registry, model and report hashes. No previous model artifact was replaced. Missing, corrupted or incompatible models withhold output. Synthetic-demo handlers remain labeled. Tests cover validation, oversized sequences, clock order, threshold equality, missing features, assignment withdrawal, absent permission, cross-patient review, transaction rollback on failed auditing, concurrent writes and review history. [Security scope](V15_SECURITY_REVIEW.md).
6. **Clinical scope.** No medication order, ECG classifier, routine forecast or patient disease-risk path consumes research scores. The timeline uses explicit fictional scenarios with a dedicated permission. Review denotes acknowledgment only.

## Actual local runs

| Suite | Passed | Failed | Skipped |
|---|---:|---:|---:|
| v1.4 baseline backend | 679 | 0 | 30 |
| Final backend | 696 | 0 | 31 |
| Authenticated PostgreSQL selection | 117 | 0 | 0 |
| v1.5 focused file | 18 | 0 | 0 |
| Stroke limits subset | 6 | 0 | 0 |
| Sepsis limits subset | 4 | 0 | 0 |
| Auth, isolation, concurrency and rollback scenario | 1 | 0 | 0 |
| Optional safety bridge | 1 | 0 | 0 |
| Frontend browser component tests | 3 | 0 | 0 |

Counts overlap. Task subsets use pytest name filters and exclude shared parameterized cases. The full suite reported 42 warnings, the authenticated suite 26. Default skips were 13 authenticated checks and one opt-in bridge rerun separately, plus four Linux deployment checks, two OCR checks, seven offline workflow cases, two Torch modules, one isolated PDF pilot and one FIFO test. The new focused tests were expanded after the first 695-pass regression. The expanded suite passed.

Production build, TypeScript no-emit check and scoped ESLint hooks, debugger, unreachable and duplicate-key rules passed. Live Chromium verified desktop and mobile scoring, contributions, review, history after restart, medication and ECG access. The separate v1.4 and v1.3 browser rehearsals passed. Standalone Next startup warning remains. [Screenshots](V15_USER_GUIDE.md). Seven legacy disease routes returned 200 on synthetic inputs. The empty pneumonia example returned 422 as expected for missing pixels. A synthetic 784-pixel payload returned 200. These are behavior checks only.

## Disposition

- Release-blocking findings remaining within the narrow demo scope — none identified in local checks. Require final CI.
- High research risk — especially sparse ICU events, 237 false alerts, four missed events, and retrospective follow-up selection. Prohibit clinical application.
- Medium — shared pipeline extraction, unverified person linkage, unweighted survey and unmodeled latency. Repeat under independent governance before expanding scope.
- Low — limited accessibility checks, local packaging warning, optional dependency and OS-specific test gaps.
- Reproduction requires the public inputs and matching versions. No clinical validation, safety certification or external endorsement is implied.
