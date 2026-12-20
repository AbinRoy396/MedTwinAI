# Development comparisons

Five profile-grouped folds. Fixed 0.5 threshold. Baseline is a fresh development comparator. No candidate was registered or promoted. [Intervals, confusion counts, calibration and feature permutations](../ai/evaluation/v22/development.json).

Task | Rows | Variant | Accuracy | Sensitivity | Specificity | ROC area | AP | Brier | FN | FP | Exact paired p
---|---|---|---|---|---|---|---|---|---|---|---
liver | 323 | baseline | 0.6378 | 0.5833 | 0.7684 | 0.7271 | 0.8767 | 0.2126 | 95 | 22 | -
liver | 323 | robust | 0.6563 | 0.6447 | 0.6842 | 0.7264 | 0.8733 | 0.212 | 81 | 30 | 0.47088
liver | 323 | interactions | 0.6099 | 0.5921 | 0.6526 | 0.6784 | 0.832 | 0.2302 | 93 | 33 | 0.24296
liver | 323 | forest | 0.6533 | 0.6842 | 0.5789 | 0.703 | 0.863 | 0.1998 | 72 | 40 | 0.60892
ckd | 229 | baseline | 0.9956 | 0.9931 | 1.0 | 1.0 | 1.0 | 0.0082 | 1 | 0 | -
ckd | 229 | median | 0.9913 | 0.9862 | 1.0 | 0.9999 | 1.0 | 0.0089 | 2 | 0 | 1.0
ckd | 229 | history | 0.8122 | 0.7172 | 0.9762 | 0.8911 | 0.9496 | 0.1251 | 41 | 2 | <0.00001
ckd | 229 | without_flags | 0.9913 | 0.9862 | 1.0 | 1.0 | 1.0 | 0.0112 | 2 | 0 | 1.0
diabetes | 576 | baseline | 0.75 | 0.7065 | 0.7733 | 0.8358 | 0.7132 | 0.1639 | 59 | 85 | -
diabetes | 576 | interactions | 0.7413 | 0.7114 | 0.7573 | 0.8116 | 0.6676 | 0.1788 | 58 | 91 | 0.63531
diabetes | 576 | trees | 0.7674 | 0.7413 | 0.7813 | 0.8421 | 0.7293 | 0.1681 | 52 | 82 | 0.22033
heart | 303 | baseline | 0.8284 | 0.7986 | 0.8537 | 0.8968 | 0.8898 | 0.127 | 28 | 24 | -
heart | 303 | interactions | 0.7723 | 0.7626 | 0.7805 | 0.842 | 0.8214 | 0.1728 | 33 | 36 | 0.01372
heart | 303 | trees | 0.8317 | 0.7986 | 0.8598 | 0.9094 | 0.9056 | 0.1254 | 28 | 23 | 1.0
stroke | 3283 | baseline | 0.682 | 0.7731 | 0.6786 | 0.7848 | 0.1062 | 0.195 | 27 | 1017 | -
stroke | 3283 | age | 0.6601 | 0.7563 | 0.6564 | 0.7651 | 0.0898 | 0.2043 | 29 | 1087 | 0.00044
stroke | 3283 | reweight | 0.6567 | 0.7899 | 0.6517 | 0.7794 | 0.1043 | 0.2077 | 25 | 1102 | <0.00001
