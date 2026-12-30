# Eligibility and information boundaries

| Condition | Partition | Units | Positive | Negative | Prevalence | Missing by feature |
|---|---|---:|---:|---:|---:|---|
| stroke | train | 3283 | 119 | 3164 | 3.62% | 0, 0, 33, 1 |
| stroke | validation | 1078 | 33 | 1045 | 3.06% | 0, 0, 16, 1 |
| stroke | test | 1109 | 46 | 1063 | 4.15% | 0, 0, 19, 3 |
| sepsis | train | 1714 | 22 | 1692 | 1.28% | 0, 0, 4, 152, 76, 0 |
| sepsis | validation | 436 | 6 | 430 | 1.38% | 0, 0, 1, 44, 19, 0 |
| sepsis | test | 1313 | 7 | 1306 | 0.53% | 0, 0, 2, 120, 4, 0 |

Each unit contributes one prediction. Stroke order is age, survey sex, BMI, BPQ020. Sepsis order is age, HR, O2Sat, Temp, SBP, Resp. ICU missing counts refer to absent six-hour means. Individual empty bins can occur more often. Per-split medians, quartiles, counts and split digests are in the [survey](../ai/v15/stroke_report.json) and [ICU](../ai/v15/sepsis_report.json) aggregates.

## Eligibility

- Stroke started with 9,971 demographic rows. Exclude 4,497 outside the examined adult population or demographic codes and four unknown outcomes. MCQ160F yes is 1, no is 2. BPQ020 yes/no maps to 1/0. Unresolved hypertension and missing BMI retain missing indicators. Age 80 is the survey's top code. No BMI outside the 10–100 envelope was observed among included records. No matching by name or probabilistic linkage.
- ICU started with 4,000 sampled files. Exclude 370 short stays, one age failure and 166 sparse windows. No observed clock/label consistency failures or early positive exclusions. All first-six-hour out-of-envelope values would be omitted and counted by channel. None were recorded by the filter. Limits in ai/v15_features.py are software bounds, not clinical normal ranges. No synthetic rows were inserted.
- For the [2019 challenge](https://physionet.org/content/challenge-2019/1.0.0/), the proxy combines suspected infection timing and a two-point SOFA deterioration. The latter must fall between 24 hours before and 12 hours after suspicion. The earlier event determines proxy onset. Published flags begin six hours before that time. The model predicts first flag transition after the landmark through row 18. It has no access to later vital signs, cultures, antibiotics, SOFA values or diagnostic codes.

## Checklist

| Check | Evidence | Finding |
|---|---|---|
| Source integrity | 4,004 hashed inputs, pinned manifest and unique content digests | Pass |
| Respondent/encounter isolation | Unique SEQN within files, one row per eligible key, distinct ICU filenames, distinct partition hashes, site B held out | Pass at released-key level |
| Prior experiment overlap | 0 hash matches against the 2,400 Phase 25 files. Separate survey cycle | Pass for available identifiers |
| Chronology | Consecutive integer ICU hours, monotone binary labels, first six bins only, mutation of future rows leaves features unchanged | Pass |
| Unknown measurements | Aggregate observed bins, training medians plus explicit missing flags. Decline windows without sufficient pulse or respiration | Pass |
| Preprocessing | Fit on train only, independent recomputation of centers, scales and medians | Pass |
| Parameter selection | C chosen by validation log loss and cutoffs by validation balanced accuracy before sealed test scoring | Pass |
| Prospective availability | Follow-up length, retrospective flag eligibility, care-related sampling and delayed documentation | Unresolved for bedside use |
| True person identity across sites | No independent linkage. No reidentification attempted | Unverifiable |

SHA-256 of v15/ plus the private key defines a deterministic fraction from its first 12 hex digits. Stroke boundaries are .6 and .8. Hospital A uses .8. Hospital B is entirely test. Clustering by person beyond source keys remains unknown. The survey may contain predictors recorded after a historical stroke. The cross-sectional response is therefore the only intended target.
