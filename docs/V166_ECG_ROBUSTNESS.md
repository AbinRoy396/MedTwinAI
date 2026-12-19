# ECG robustness · candidate held

## Late arrival supplement

After the initial cutoff, 84 additional checksum-verified subjects became available from the original 160 selected. Running python -m scripts.v166_supplement with the original private locks and hash-verified frozen candidate produced [separate results](../ai/evaluation/v166/ecg_late_arrivals.json). Only the membership lock filename parameter was added to the scorer after 8e770fc. No retraining or threshold changes. Accuracy was 71/84 (84.52%) versus 65/84 (77.38%). Misses fell from ten to nine and false positives from nine to four. The screen retained 81 unmodified signals and zero noisy signals. The two fold 10 panels together cover 127/160, with 33 unavailable. No claim of complete acquisition or clinical approval.

The binary logistic candidate uses the existing 1,447 development subjects outside the original benchmark, 0.03 mV Gaussian noise augmentation, a third-order 0.5–23 Hz bandpass, robust scaling by median lead standard deviation and per-lead amplitude and derivative statistics. Fixed C 0.1 and cutoff 0.5. Training precedes scoring. No patient-facing inference. The new offline quality rule checks for amplitude, abrupt discontinuities, sustained dropout, clipping and median absolute second differences. It does not change runtime screening.

The [PTB-XL 1.0.3](https://physionet.org/content/ptb-xl/1.0.3/) extension uses subject, recording and signal exclusions. Only one waveform per person is kept. Reject missing or checksum-mismatched files. Each input must be 12 ordered leads, ten seconds at 100 Hz with valid conversion to mV. Mains interference cannot be directly characterized at that rate. Higher-rate checks use synthetic regression fixtures. No adjudicated quality labels establish the false rejection rate.

| Panel | Verified | Earlier candidate | Filtered and augmented | 95% accuracy interval | New screen retained |
|---|---:|---:|---:|---:|---:|
| Secondary fold 9 | 170 of 182 | 81.18% | 84.71% | 78.82–90.00% | 164 |
| Partial fold 10 | 43 of 160 | 86.05% | 90.70% | 81.40–97.67% | 42 |

These are unfiltered decision denominators before abstention. Fold 9 was added separately after download failures, excluding prior benchmark subjects. Fold 10 reflects availability at the frozen analysis cutoff. Its partial estimate was inspected before acquisition completed. Neither panel establishes generalization outside PTB-XL. Keep the private fold membership locks with the raw inputs. Do not tune on either panel.

On the larger panel the new model missed 16 positives and generated ten false positives versus 17 and 15. Unmodified coverage rose from 124 to 164. The new screen rejected every noisy recording and every missing lead. It still retained three motion cases and one clipped case. Raw offline noise accuracy reached 84.71%, with no screened noise accuracy available. Baseline drift was processed rather than reliably detected. The 90% acceptable-recording target remains unverified. See [full metrics](../ai/evaluation/v166/ecg_robustness.json) for stress conditions, conditional estimates, calibration, subgroup results and confusion counts. Automated diagnosis remains WITHHELD.
