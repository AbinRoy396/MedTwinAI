# Independent score recalculation

The protocol, cohort rules and training/scoring code were committed before model fitting (3d09a24, 0217e7a). The source manifest digest was locked after acquisition. Model seals were written before held-out scoring. No alternate fits or cutoff changes followed test access.

The private export has one row per held-out unit containing its key, binary label and score. scripts/v15_verify.py reloads locked inputs and private predictions, verifies model, report and split digests, and checks registry correspondence. It recomputes training statistics and reconstructs logistic scores from scalar terms in fixed feature order. Confusion counts use binary-index histograms. ROC-AUC uses average ranks for ties. AP groups identical scores at each descending cutoff. Brier error is mean squared residual. Calibration bins, operating points, subgroup metrics and inferred lead times are checked separately.

| Check | Stroke | ICU |
|---|---:|---:|
| Held-out predictions matched | 1,109 | 1,313 |
| Eligible resamples checked | 1,000 | 997 |
| Absolute numeric tolerance | 1e-10 | 1e-10 |
| Discrepancies remaining | 0 | 0 |

The independent implementation recalculates the selected validation threshold, checks the winning recorded validation loss and verifies held-out predictions against the packaged coefficients. It shares the cohort parser and is a separate scoring pass by the same engineer. It does not constitute independent clinical review, outcome adjudication or independent retraining at another institution. Machine precision and rare-event instability remain material. The hospital B holdout supplies cross-site evidence within one public collection. Neither model was prospectively validated. [Reproduction](V15_REPRODUCIBILITY.md).
