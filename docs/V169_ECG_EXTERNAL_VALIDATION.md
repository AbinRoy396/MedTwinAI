# Frozen ECG transfer test

**External acceptance withheld.** The v168 binary candidate retains its original within-PTB-XL point-estimate PASS only. The external task differs. Its numerical stress test missed the existing sensitivity, specificity and AUROC floors. No transfer to five-label ECG or automatic diagnosis.

## Cohorts and compatibility

* [Original confirmation replication](../ai/evaluation/v169/ecg_replication.json). Recomputed the 256-person membership digest, checked development and waveform exclusions and reproduced the threshold decisions. Weights d96dda77c27cde4e2aef0bee72a2a33bf224bd9d41276a803bb336f91361479f and threshold .34 stayed frozen. This was a reused panel. Across six device groups with at least five examples per class, sensitivity ranged .500–.950 and specificity .667–.905. Across three qualifying site groups sensitivity ranged .667–.913 and specificity .717–.864. Small descriptive strata cannot establish device invariance.
* [New external records](../ai/evaluation/v169/ecg_external.json). Seed 169 sampled 160 without replacement from numbered records 1–900 in the [CPSC 2018 g1 archive](https://physionet.org/content/challenge-2021/1.0.3/training/cpsc_2018/g1/). This restricted frame is not representative of the entire challenge. All 320 files matched pinned source checksums. Verify 12 leads in order, 500 Hz and 1,000 counts per mV. Use the first ten seconds, divide by gain and polyphase downsample to 100 Hz. No exclusions or exact duplicate input arrays against development. Patient identity, device and center linkage remain unverified. Report recording counts only.
* Proxy diagnosis mapping uses isolated 426783006 as the reference and one or more of the other eight recognized challenge findings as positive. Reject mixed, missing or unknown mappings. [Challenge labels](https://moody-challenge.physionet.org/2020/) include rhythm and conduction abnormalities. Sinus rhythm does not establish PTB-XL NORM, and the target finding sets differ. This shift bars definitive external validation. No fitting or threshold adjustments on these records.

## Results at the frozen operating point

| Panel | Accuracy (95% CI) | Sensitivity (95% CI) | Specificity (95% CI) | AUROC | AP | Brier | FP / FN |
|---|---|---|---|---|---|---|---|
| PTB-XL historical 256 | .824 (.781–.867) | .861 (.795–.908) | .777 (.691–.844) | .878 | .908 | .146 | 25 / 20 |
| CPSC all 160 | .744 (.675–.806) | .776 (.698–.838) | .577 (.389–.745) | .745 | .934 | .216 | 11 / 30 |
| CPSC retained 148 | .730 (.649–.797) | .764 (.682–.831) | .560 (.371–.733) | .737 | .928 | .222 | 11 / 29 |

134/160 proxy positives. Accuracy fell below always predicting positive. AP must be interpreted against .838 prevalence. Screening removed 11 proxy positives and one reference recording. Conditional accuracy fell. Specificity was .769 in the female group and .385 in the male group, with only 13 reference records each. Specificity under age 60 was .684 versus .286 at age 60 or above. Treat these as uncertain descriptive differences.

| Condition | Retained / 160 | Rejected | All accuracy | Retained accuracy |
|---|---|---|---|---|
| Clean | 148 | 7.5% | .744 | .730 |
| Noise | 0 | 100% | .738 | Undefined |
| Gain | 137 | 14.4% | .744 | .715 |
| Missing lead | 0 | 100% | .831 | Undefined |
| Baseline drift | 150 | 6.25% | .744 | .740 |
| Motion proxy | 1 | 99.4% | .388 | Single class |
| Clipping | 1 | 99.4% | .694 | Single class |

These perturbations probe behavior only. Drift remained largely undetected. Require a patient-keyed, site- and device-labeled external panel with harmonized cardiologist-reviewed normal and abnormal definitions before claiming generalization. Preserve the failed transfer result and exclude this panel from future untouched tests.
