# V3.2 candidate comparisons

Accuracy / sensitivity / specificity / AUROC. Constrained decisions use the same calibrated scores and fold-specific cutoffs. See [curves](../ai/evaluation/v32/curves.png).

Task | Method | Metrics | FP | FN | Brier
--- | --- | --- | --- | --- | ---
ckd | logistic | 0.978 / 0.986 / 0.964 / 0.999 | 3 | 2 | 0.017
ckd | balanced_forest | 0.969 / 0.966 / 0.976 / 0.998 | 2 | 5 | 0.0246
ckd | boosting | 0.978 / 0.986 / 0.964 / 0.999 | 3 | 2 | 0.0173
ckd | mean | 0.983 / 0.986 / 0.976 / 0.999 | 2 | 2 | 0.0168
ckd | calibrated | 0.983 / 0.986 / 0.976 / 0.999 | 2 | 2 | 0.0104
ckd | constrained | 0.983 / 0.993 / 0.964 | 3 | 1 | same scores
ckd | missing_only | 0.817 / 0.793 / 0.857 / 0.856 | 12 | 30 | 0.1451
ckd | age_bp | 0.646 / 0.834 / 0.321 / 0.714 | 57 | 24 | 0.2091
ckd | reduced | 0.969 / 0.979 / 0.952 / 0.996 | 4 | 3 | 0.0276
diabetes | logistic | 0.781 / 0.577 / 0.891 / 0.839 | 41 | 85 | 0.1535
diabetes | balanced_forest | 0.767 / 0.706 / 0.800 / 0.833 | 75 | 59 | 0.161
diabetes | boosting | 0.769 / 0.617 / 0.851 / 0.824 | 56 | 77 | 0.1599
diabetes | mean | 0.767 / 0.612 / 0.851 / 0.840 | 56 | 78 | 0.1531
diabetes | calibrated | 0.769 / 0.592 / 0.864 / 0.839 | 51 | 82 | 0.1536
diabetes | constrained | 0.766 / 0.776 / 0.760 | 90 | 45 | same scores
diabetes | without_glucose | 0.714 / 0.398 / 0.883 / 0.765 | 44 | 121 | 0.1851
diabetes | without_insulin | 0.780 / 0.572 / 0.891 / 0.840 | 41 | 86 | 0.1527
diabetes | reduced | 0.705 / 0.383 / 0.877 / 0.745 | 46 | 124 | 0.1913
heart | logistic | 0.842 / 0.770 / 0.902 / 0.903 | 16 | 32 | 0.1207
heart | balanced_forest | 0.828 / 0.770 / 0.878 / 0.909 | 20 | 32 | 0.1269
heart | boosting | 0.812 / 0.755 / 0.860 / 0.897 | 23 | 34 | 0.1301
heart | mean | 0.842 / 0.784 / 0.890 / 0.910 | 18 | 30 | 0.1215
heart | calibrated | 0.842 / 0.791 / 0.884 / 0.906 | 19 | 29 | 0.1203
heart | constrained | 0.825 / 0.856 / 0.799 | 33 | 20 | same scores
liver | logistic | 0.706 / 0.908 / 0.221 / 0.733 | 74 | 21 | 0.1794
liver | balanced_forest | 0.672 / 0.732 / 0.526 / 0.710 | 45 | 61 | 0.1943
liver | boosting | 0.693 / 0.873 / 0.263 / 0.706 | 70 | 29 | 0.1908
liver | mean | 0.693 / 0.860 / 0.295 / 0.722 | 67 | 32 | 0.1827
liver | calibrated | 0.712 / 0.939 / 0.168 / 0.719 | 79 | 14 | 0.184
liver | constrained | 0.622 / 0.575 / 0.737 | 25 | 97 | same scores
liver | raw | 0.724 / 0.934 / 0.221 / 0.736 | 74 | 15 | 0.1783
stroke | logistic | 0.964 / 0.000 / 1.000 / 0.781 | 0 | 119 | 0.0338
stroke | balanced_forest | 0.907 / 0.202 / 0.933 / 0.721 | 211 | 95 | 0.0755
stroke | boosting | 0.964 / 0.000 / 1.000 / 0.744 | 0 | 119 | 0.0341
stroke | mean | 0.964 / 0.000 / 1.000 / 0.740 | 0 | 119 | 0.0386
stroke | calibrated | 0.964 / 0.000 / 1.000 / 0.734 | 0 | 119 | 0.0341
stroke | constrained | 0.746 / 0.605 / 0.751 | 788 | 47 | same scores
stroke | raw | 0.964 / 0.000 / 1.000 / 0.781 | 0 | 119 | 0.0337

Stroke at .50 missed every positive with the calibrated model. The constrained rule detected 2/32 younger and 70/87 older respondents at a cost of 788 false positives. This measures reported history only. Liver sensitivity dropped from .939 to .575 when targeting specificity. Diabetes missed 45 with 90 false alarms. Heart missed 20 with 33 false alarms. No cutoff here changes an original gate.
