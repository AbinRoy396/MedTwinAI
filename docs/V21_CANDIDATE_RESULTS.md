# Candidate results

## Table B

[Verified locks](../ai/evaluation/v21/candidates.json) contain the actual private artifact SHA-256 values, thresholds and source digests. Every load followed a hash check. Nested candidates were checked against stored feature order and threshold. No tuning, promotion or new external evaluation occurred. Reference [full candidate metrics and uncertainty](V170_CHALLENGERS.md), [protocol](V170_MASTER_PROGRESS.md) and [comparative studies](V2_EXPERIMENT_REGISTER.md).

Candidate | Parent | Development evidence | Independent or paired evidence | Decision
---|---|---|---|---
CKD histogram boosting | 1 | UCI 336, outer accuracy .9651 | No matched fresh cohort | Blocked, missingness shortcut risk
Diabetes Extra Trees | 4 | OpenML 37, .7569 | No matched fresh cohort | Blocked, need Pima-compatible patients
Heart Extra Trees | 9 | Cleveland, .8284 | No matched fresh cohort | Blocked, need keyed angiography
Liver logistic regression | 10 | ILPD, .6378 | No matched fresh cohort | Failed development floors
Frozen cutoff .216 | 23 | Same weights, development .8632 | Exposed 105 rows, 7 fewer false positives and 2 extra misses | Blocked
Binary ECG feature pipeline | 26 | Development .8079 | Additional same-archive 400 persons, .8075, 43 fewer misses and one more false alarm | Failed sensitivity

Nested percentages estimate the selection procedure across folds with potentially different estimators. They are not test scores for the final artifacts. The later calibration fits were transient and cannot be attached to these checkpoints. The pneumonia CNN, sepsis GRU and prior-stroke challenger retain their earlier failures in the linked table. Their exposed panels remain ineligible. No original inherits a replacement decision.
