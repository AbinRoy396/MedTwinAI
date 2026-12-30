# v1.6.9 validation audit

[Original decisions](V169_ALL_28_MODELS.md) · [Model recovery](V169_MODEL_RECOVERY.md) · [Cohorts and access](V169_INDEPENDENT_EVIDENCE.md) · [ECG transfer](V169_ECG_EXTERNAL_VALIDATION.md) · [Execution](V169_FINAL_EXECUTION_REPORT.md)

At db17180 the 28 original file hashes matched, all v168 decisions recomputed and six focused baseline checks passed. A fresh Windows environment rebuilt from the unchanged 59 pins loaded all 28, reran 21 inference paths, and reproduced every threshold decision. All seven published partition reconstructions matched. The five-output ECG probe remains excluded. For 9 and 19 the current replay reproduces contaminated Cleveland diagnostics only. [Prior Swiss and VA results](../ai/evaluation/v168/exposed_sites.json) remain the admissible original site comparisons. The newer heart tests involve different weights.

## Reconciliation

* 28 original models, 21 with inference, 20 with usable benchmark panels. Six have a subject-separated benchmark (3, 20, 21, 26, 27, 28). Public identifiers are dataset scoped.
* Zero original PASS, 14 FAIL and 14 BLOCKED. Six blocks reflect unresolved patient identity after numerical qualification. Eight have no eligible endpoint or inputs. Zero unassessed.
* One original (20) has a documented different-hospital-system research holdout with subject partition keys. The [PhysioNet 2019 data](https://archive.physionet.org/challenge/2019/) use system A for development and B for evaluation in scripts/v15_data.py. This historical external test failed. No new fully patient-verified external original evaluation. No claim of person linkage across hospitals.
* One replacement retains its prior within-archive binary research PASS. No external acceptance, new accepted replacements or authorized clinical predictions.

The existing [task-specific policy](../scripts/v167_policy.py) is unchanged. Every acceptable panel must meet sensitivity, specificity, AUROC and average precision above prevalence. Numerical failure takes precedence. Identity or label uncertainty prevents acceptance. This cycle permits no automatic upgrade of an old decision. Original scores are never replaced with candidate scores. The raw legacy screen has no decision role.

[Machine decisions](../ai/evaluation/v169/decisions.json) link each original to its task, horizon, threshold where defined, reason and panel cycle. [Fresh metrics](../ai/evaluation/v169/fresh_evaluation_results.json) include FP/FN, precision, F1, confusion counts, AUROC, average precision, Brier score, ten-bin calibration error and 95% bootstrap accuracy intervals. Bootstraps use seed 163 and 1,000 draws clustered by available subject keys. Supplemental single-record bounds use Wilson intervals. Multiple observations without keys, small event counts, site shift, prior inspection and selection on development predictions limit inference. No clinical benefit or approval follows from these estimates.
