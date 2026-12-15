# ECG evaluation • 15 December 2026

**Deployment decision — withhold classification.** All 33 accepted AFIB training windows came from one person. The classifier missed 34 of 140 accepted AFIB test windows. No model weights, classification scores or probabilities are served.

## Reproduce from the repository root

Use Python 3.12 and an isolated environment. The download checks 144 signal, header and annotation files against the PhysioNet SHA-256 manifest in an ignored cache under tmp/safety13-mitdb.

~~~powershell
py -3.12 -m venv .venv-research
$python = ".\.venv-research\Scripts\python.exe"
& $python -m pip install -r backend/requirements-demo.txt numpy==1.26.4 scipy==1.17.1 scikit-learn==1.7.2 wfdb==4.3.0
$env:PYTHONPATH = ".;backend"
& $python scripts/fetch_ecg_research.py
& $python scripts/evaluate_ecg.py
~~~

Source — Moody GB and Mark RG, [MIT-BIH Arrhythmia Database 1.0.0](https://physionet.org/content/mitdb/1.0.0/) via PhysioNet. Follow the linked license for reuse. See [record selection and annotation notes](https://physionet.org/files/mitdb/1.0.0/mitdbdir/intro.htm). Public data stay outside patient history. Offline WFDB decoding supports the source format independently of the narrower upload parser.

Channel zero at 360 Hz yielded 2,880 complete nonoverlapping 30-second windows across 48 records. Quality checks accepted 2,728. The fixed split keeps 201 and 202 together because they share a subject.

| Split | Records | Accepted N | Accepted AFIB | Positive records |
|---|---|---:|---:|---|
| Training | Remaining 29 | 1140 | 33 | 201, 202 |
| Validation | 101 106 113 118 203 217 228 231 | 272 | 31 | 203, 217 |
| Test | 100 103 109 116 121 200 210 219 221 232 234 | 361 | 140 | 210, 219, 221 |

## Peak localization independent of rhythm labels

Audit replay with qrs-energy-1.3.0-r2 reproduced all counts. Training records were 102 104 105 107 108 111 112 114 115 117 119 122 123 124 201 202 205 207 208 209 212 213 214 215 220 222 223 230 233. Use the last rhythm change (+ annotation) at or before each start and reject changes strictly inside. No qualifying test windows from 232 entered classification. There was no validation-driven model search in the replay. Historical use of these records during development cannot be ruled out.

Of 660 test windows, 602 passed. Match reference beat symbols `NLRBAaJSVFrejnE/fQ` one-to-one within ±54 samples (150 ms). On accepted windows, 23,494 matches out of 23,499 detections and 23,704 reference beats give 99.98% precision and 99.11% sensitivity. Including rejected windows as misses gives 23,494 / 25,450 (92.31%) sensitivity. This tolerance does not establish precise fiducial timing or interval accuracy.

## Offline rhythm experiment

Only sustained (N and (AFIB rhythm annotations qualify. Exclude transitions and other labels. Of 1,828 N and 205 AFIB eligible windows before quality checks, 1,773 and 204 remain. N describes rhythm annotations and does not certify a healthy ECG.

rr-svc-v1 uses RR coefficient of variation, median absolute successive change divided by median RR, RMS successive change divided by mean RR and fraction of successive changes over 50 ms in magnitude. Fit StandardScaler and balanced LinearSVC (C=1, dual=False, seed 13) on training data alone. Compare with predicting training majority N. Matrices use actual rows and predicted columns in N, AFIB order. Metrics are percentages. Undefined precision is scored zero.

| Split and method | Accuracy | Matrix |
|---|---:|---|
| Validation majority | 89.77 | [[272,0],[31,0]] |
| Validation SVC | 92.08 | [[249,23],[1,30]] |
| Test majority | 72.06 | [[361,0],[140,0]] |
| Test SVC | 92.42 | [[357,4],[34,106]] |

| Split and method | Class | Precision | Recall / sensitivity | Specificity | F1 |
|---|---|---:|---:|---:|---:|
| Validation majority | N | 89.77 | 100 | 0 | 94.61 |
| Validation majority | AFIB | 0 | 0 | 100 | 0 |
| Validation SVC | N | 99.60 | 91.54 | 96.77 | 95.40 |
| Validation SVC | AFIB | 56.60 | 96.77 | 91.54 | 71.43 |
| Test majority | N | 72.06 | 100 | 0 | 83.76 |
| Test majority | AFIB | 0 | 0 | 100 | 0 |
| Test SVC | N | 91.30 | 98.89 | 75.71 | 94.95 |
| Test SVC | AFIB | 96.36 | 75.71 | 98.89 | 84.80 |

## Independent error review

Of 660 test windows, 154 failed rhythm eligibility. Five eligible N windows failed quality checks, leaving 501 predictions. Across splits quality removed 46/4/5 N and 0/1/0 AFIB windows in train/validation/test order. Counting the five test abstentions as unsuccessful yields 463/506 (91.50%) correct among rhythm-eligible windows. No accuracy is defined for the other 154. Accepted-window balanced accuracy was 87.30%, versus 50% for majority.

| Test record | True N | False AFIB | Missed AFIB | True AFIB | AFIB recall |
|---|---:|---:|---:|---:|---:|
| 210 | 0 | 0 | 21 | 31 | 59.62% |
| 219 | 1 | 4 | 12 | 28 | 70.00% |
| 221 | 0 | 0 | 1 | 47 | 97.92% |
| Remaining | 356 | 0 | 0 | 0 | Undefined |

All four false positives occurred among five accepted N windows on 219. The high pooled specificity hides this concentration. RR irregularity alone does not establish rhythm etiology. Nominal 95% Wilson intervals treating windows as independent are 67.99–82.07% for AFIB recall, 97.19–99.57% for specificity and 89.76–94.42% for accuracy. Correlation makes these intervals optimistic. With three positive test subjects, patient-level precision is poorly determined. The subject-specific recall range is more informative here.

Adjacent windows are correlated. Accuracy weights long episodes heavily. These estimates exclude difficult windows and other rhythms. Ectopy, missed beats and motion can alter all four features. Generalization across devices, populations, leads and sampling rates remains unknown. Require more independent positive subjects, external validation, calibration and qualified review before reconsidering deployment.
