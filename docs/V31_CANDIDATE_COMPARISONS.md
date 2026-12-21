# V3.1 candidate comparisons

Development folds only. Nested decisions use fold-specific cutoffs on the same ExtraTrees scores. Probability metrics are unchanged. No candidate is eligible for deployment. [Intervals and calibration bins](../ai/evaluation/v31/candidates).

Task | Rule | Accuracy / sensitivity / specificity | Balanced accuracy | AUROC | AP | Brier | TN FP FN TP
---|---|---|---|---|---|---|---
ckd | V2.5 logistic | 0.987 / 0.993 / 0.976 | 0.9846 | 0.9998 | 0.9999 | 0.0073 | [82, 2, 1, 144]
ckd | Trees .50 | 0.996 / 1.000 / 0.988 | 0.994 | 1.0 | 1.0 | 0.0141 | [83, 1, 0, 145]
ckd | Trees nested | 0.991 / 0.986 / 1.000 | 0.9931 | 1.0 | 1.0 | 0.0141 | [84, 0, 2, 143]
heart | V2.5 logistic | 0.832 / 0.777 / 0.878 | 0.8275 | 0.8974 | 0.8914 | 0.1251 | [144, 20, 31, 108]
heart | Trees .50 | 0.835 / 0.813 / 0.854 | 0.8333 | 0.9123 | 0.8985 | 0.1216 | [140, 24, 26, 113]
heart | Trees nested | 0.832 / 0.806 / 0.854 | 0.8297 | 0.9123 | 0.8985 | 0.1216 | [140, 24, 27, 112]
liver | V2.5 logistic | 0.697 / 0.956 / 0.074 | 0.5149 | 0.7219 | 0.8765 | 0.1842 | [7, 88, 10, 218]
liver | Trees .50 | 0.690 / 0.930 / 0.116 | 0.5228 | 0.7099 | 0.8739 | 0.1848 | [11, 84, 16, 212]
liver | Trees nested | 0.563 / 0.452 / 0.832 | 0.6417 | 0.7099 | 0.8739 | 0.1848 | [79, 16, 125, 103]
diabetes | V2.5 logistic | 0.778 / 0.572 / 0.888 | 0.7301 | 0.8399 | 0.7196 | 0.1534 | [333, 42, 86, 115]
diabetes | Trees .50 | 0.778 / 0.552 / 0.899 | 0.7255 | 0.8349 | 0.7015 | 0.1605 | [337, 38, 90, 111]
diabetes | Trees nested | 0.766 / 0.726 / 0.787 | 0.7565 | 0.8349 | 0.7015 | 0.1605 | [295, 80, 55, 146]
stroke | V2.5 logistic | 0.964 / 0.000 / 1.000 | 0.5 | 0.7817 | 0.0944 | 0.0338 | [3164, 0, 119, 0]
stroke | Trees .50 | 0.964 / 0.000 / 1.000 | 0.5 | 0.759 | 0.0907 | 0.0338 | [3164, 0, 119, 0]
stroke | Trees nested | 0.678 / 0.689 / 0.678 | 0.6835 | 0.759 | 0.0907 | 0.0338 | [2145, 1019, 37, 82]

## Decisions

All fitted study variants below are separate from the locked originals. Rejection is specific to promotion in this cycle.

Candidate | Status | Main reason
---|---|---
CKD trees | DEVELOPMENT ONLY | Higher Brier loss and uncertain measurement timing
Heart trees | DEVELOPMENT ONLY | Better ranking with four more false alarms
Liver nested cutoff | REJECTED | 125 missed positives
Diabetes nested cutoff | DEVELOPMENT ONLY | 42 additional false alarms compared with .50
Stroke nested cutoff | REJECTED | 1,019 false alarms
Image conditional reflection | DEVELOPMENT ONLY | 10 new misses under artificial borders
ECG augmentation | REJECTED | More total clean errors and noise sensitivity
GRU trailing mean | DEVELOPMENT ONLY | One delay and no adjudicated onset

All remaining fixed tree score rules stay DEVELOPMENT ONLY. No candidate is ready for confirmation or replacement.
