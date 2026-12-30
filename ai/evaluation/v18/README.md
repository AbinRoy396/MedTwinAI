# v1.8 independent evidence extension

The eight release blockers remain open. The research experiments below do not certify any release model. See the [inventory and decision](../v165/README.md), [candidate records](../v165/candidates.json), [frozen protocol](../v19/protocol.md), [verification](../v165/verification.md) and [recovery analysis](../v17/README.md).

## Additional ECG comparison

The [PTB-XL 1.0.3](https://physionet.org/content/ptb-xl/1.0.3/) sample adds 320 fold-10 subjects. Sampling used seed 165, excluded the original Phase 22 selection, v1.6.4 subjects and all previous locally staged PTB-XL signals by patient and waveform checksum, and retained one record per person. Verify official header and signal hashes and the locked ordered digest before inference. Records with no diagnostic code or simultaneous normal and abnormal codes were excluded during sampling. There were 184 abnormal and 136 normal records. This tests subject generalization within PTB-XL. Training-site overlap is possible.

| Frozen binary model | Accuracy (95% interval) | Sensitivity | Specificity | Misses | False positives | AUROC | Brier | ECE |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Phase 22 | 71.88% (66.88–76.56) | 62.50% | 84.56% | 69 | 21 | .810 | .221 | .173 |
| v1.6.3 candidate | 77.50% (72.81–81.88) | 76.63% | 78.68% | 43 | 29 | .873 | .154 | .097 |

| Condition | Screen retained | Candidate accuracy before screen | Specificity before screen | Specificity among retained |
|---|---:|---:|---:|---:|
| Unmodified | 234/320 | 77.50% | 78.68% | 75.96% |
| Added Gaussian noise | 92/320 | 70.00% | 35.29% | 37.50% |
| Gain ×1.2 | 228/320 | 78.13% | 75.74% | See JSON |
| Lead II absent, baseline wander, transient gain or clipping | 0/320 each | Offline stress only | See JSON | Undefined |

**Reject promotion.** Coverage of 73.13% on unmodified signals fell below the exploratory 90% floor. Noise severely reduced specificity. Offline unfiltered comparisons intentionally include rejected waveforms. Runtime research screening abstains before model loading. The quality thresholds are engineering heuristics. The 100 Hz data cannot separate mains frequencies above Nyquist. Higher-rate single-lead behavior was tested with synthetic signals only. No clinician usability or blinded interpretation study occurred.

The [full ECG record](ecg.json) includes 1,000-resample accuracy intervals, Wilson sensitivity and specificity intervals, calibration, AUPRC, class metrics, TN/FP/FN/TP and subgroup results. Unmodified candidate accuracy varied from 73.6% to 82.2% among three reportable site groups and from 70.0% to 82.4% among four device groups. Strata require at least 20 site or device records and five per class. Age, sex and overlapping diagnostic-code screens are descriptive. The score cannot discriminate individual MI, CD, STTC or HYP diagnoses. Five-output release ECG remains blocked and automated diagnosis withheld.

## Sepsis replay and prospective dependencies

Replayed the checksum-verified Phase 25 [PhysioNet 2019](https://physionet.org/content/challenge-2019/1.0.0/) test split. Stays were disjoint and inputs and probabilities matched the stored replay. This is a retrospective within-site test. Use the current and preceding five hours only, with missing indicators and time since observation. Exclude invalid schemas, nonconsecutive hours, duplicate files and empty windows. Stop at ICU hour 48. A threshold crossing can fire once per six-hour cooldown. False alerts are emissions on label-negative hours, divided by total observed hours/24. Repeated positive alerts are counted in precision and the first hit per stay in sensitivity.

| Site | Hours | Alerts | False alerts per patient-day | Alert precision | Positive stays detected | Median hours after first positive label among hits |
|---|---:|---:|---:|---:|---:|---:|
| A | 6,305 | 375 | 1.408 | 1.33% | 4/9 | 2.5 |
| B | 6,310 | 243 | 0.894 | 3.29% | 6/6 | 4 |

The [sepsis results](sepsis.json) include patient-clustered hourly accuracy intervals, discrimination and calibration. Six positive stays give little precision. The challenge labels are shifted relative to onset. Neither the first positive label nor time since that label establishes clinical lead time. Clinical lead time remains null. For a new task require adjudicated timestamped onset, a six-hour prediction horizon after each event-free landmark, no post-onset predictions, censoring when follow-up is incomplete and separate hospital holdouts. Review alert burden and missed cases before any live use.

## Evidence still required

The [eight individual recovery records](../v164/blockers.md) remain applicable. Require lawful access, signed source and split records, enough endpoint cases and controls for the [planned precision](../v19/protocol.md) and independent patient exclusions. The private preflight checks identifiers, timing, modality masks, overlapping exposures, adjudication fields and follow-up. Metadata declarations cannot independently prove lawful access, dose validity or clinical truth.

1. Release ECG needs a checkpoint-linked training manifest or an independent five-label cohort.
2. Fusion needs linked structured, ECG and image encounters with aligned lab and medication histories as available. Evaluate against single modalities on identical subjects. No linked dataset was available.
3. ADR requires timed exposure, severity-adjudicated events and verified non-events.
4. DDI requires overlapping drugs with independently adjudicated interactions. Rule outputs remain separate.
5. Treatment response requires dose, change history, baseline, response definition and verified longitudinal follow-up.
6. Pneumonia requires matched imaging, ten presentation features and independent reference diagnoses.
7. Sepsis requires the new onset and timing contract above.
8. Stroke requires a verified stroke-free index and incident outcome over a year with adequate censoring information. Historical [NHANES results](../v164/stroke.json) cannot answer that question. Both earlier operating points remain rejected.
