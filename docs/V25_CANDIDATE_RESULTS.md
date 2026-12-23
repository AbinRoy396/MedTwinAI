# Development comparisons

Fixed thresholds and fold-specific preprocessing. Paired tests compare correct calls against the first arm in each condition. Holm adjustment across nine comparisons. [Aggregate intervals, calibration and confusion counts](../ai/evaluation/v25).

Task | Arm | Condition | N | Accuracy | Sensitivity | Specificity | AUROC | AP | Brier | FN | FP | Holm p
---|---|---|---|---|---|---|---|---|---|---|---|---
architectures | plain | all | 1447 | 0.8404 | 0.8369 | 0.8432 | 0.9149 | 0.9046 | 0.1157 | 106 | 125 | -
architectures | residual | all | 1447 | 0.8093 | 0.8631 | 0.7654 | 0.9061 | 0.9012 | 0.1343 | 89 | 187 | 0.01221
image | control | clean | 393 | 0.9364 | 0.9667 | 0.8387 | 0.9861 | 0.9958 | 0.0418 | 10 | 15 | -
image | control | black | 393 | 0.7634 | 1.0 | 0.0 | 0.9469 | 0.983 | 0.236 | 0 | 93 | -
image | control | shuffled | 393 | 0.8931 | 0.9433 | 0.7312 | 0.9303 | 0.9764 | 0.0884 | 17 | 25 | -
image | exchange | clean | 393 | 0.9288 | 0.9567 | 0.8387 | 0.9831 | 0.9949 | 0.0493 | 13 | 15 | 1
image | exchange | black | 393 | 0.9237 | 0.9633 | 0.7957 | 0.9809 | 0.9943 | 0.0537 | 11 | 19 | 1.16e-11
image | exchange | shuffled | 393 | 0.9364 | 0.9633 | 0.8495 | 0.9823 | 0.9947 | 0.0486 | 11 | 14 | 0.02731
ckd | control | all | 229 | 0.9869 | 0.9931 | 0.9762 | 0.9998 | 0.9999 | 0.0073 | 1 | 2 | -
ckd | ablate | all | 229 | 0.9738 | 0.9862 | 0.9524 | 0.999 | 0.9994 | 0.0136 | 2 | 4 | 1
diabetes | control | all | 576 | 0.7778 | 0.5721 | 0.888 | 0.8399 | 0.7196 | 0.1534 | 86 | 42 | -
diabetes | ablate | all | 576 | 0.7049 | 0.3582 | 0.8907 | 0.7449 | 0.5823 | 0.1915 | 129 | 41 | 0.0004434
heart | control | all | 303 | 0.8317 | 0.777 | 0.878 | 0.8974 | 0.8914 | 0.1251 | 31 | 20 | -
heart | ablate | all | 303 | 0.7756 | 0.7266 | 0.8171 | 0.8583 | 0.8437 | 0.1508 | 38 | 30 | 0.05754
liver | control | all | 323 | 0.6966 | 0.9561 | 0.0737 | 0.7219 | 0.8765 | 0.1842 | 10 | 88 | -
liver | ablate | all | 323 | 0.6997 | 0.9737 | 0.0421 | 0.666 | 0.8317 | 0.1964 | 6 | 91 | 1
stroke | control | all | 3283 | 0.9638 | 0.0 | 1.0 | 0.7817 | 0.0944 | 0.0338 | 119 | 0 | -
stroke | balanced | all | 3283 | 0.9638 | 0.0 | 1.0 | 0.7818 | 0.0957 | 0.0338 | 119 | 0 | 1
