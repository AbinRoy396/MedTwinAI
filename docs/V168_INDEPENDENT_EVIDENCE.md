# Independent evidence and acquisition

## Six numerical qualifiers

[Reconstructed split fingerprints](../ai/evaluation/v168/dataset_provenance.json) cover ordered feature profiles or exact pixel bytes. Individual membership stays in private storage. These are deterministic reconstructions from loader code, artifact metadata and pinned sources. None of the six includes a verifiable patient-to-partition crosswalk. All six benchmarks were previously inspected, so original test-set tuning cannot be excluded merely by replay. No new patient-keyed counterpart was obtained.

| Original | Train / validation / test | Audit and required evidence |
|---|---|---|
| 2 | 300 / internal / 100 | [UCI CKD](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease) seed 42, zero shared profiles. Recover hospital patient mapping |
| 5 | 576 / internal / 192 | [OpenML 37](https://www.openml.org/d/37) zero shared profiles. Require Pima-compatible patient keys and units |
| 8 | 303 / internal / 293 | [Cleveland and Hungary](https://archive.ics.uci.edu/dataset/45/heart+disease) zero shared profiles, one repeated test profile. Link site identities |
| 16 | 4708 / 524 / 624 | [PneumoniaMNIST](https://medmnist.com/) eight train-validation image matches, zero train-test, three repeated test images. Recover patient and study IDs before re-splitting |
| 22 | 200 / 100 / 100 | UCI CKD with no exact cross-partition match. Require the same patient mapping as 2 |
| 24 | 284 / 143 / 143 | [UCI ILPD](https://archive.ics.uci.edu/dataset/225/ilpd) with no shared profiles. Require patient-linked labs, collection time and diagnosis |

Internal denotes development within training data. No independent validation partition is claimed. Reusing another mirror of the same source cannot resolve these gaps.

## New sources

[PTB-XL 1.0.3](https://physionet.org/content/ptb-xl/1.0.3/) supplied checksum-verified 100 Hz ten-second signals. Select one recording per patient, diagnostic superclass present, excluding NORM mixed with abnormal codes. Remove earlier benchmark subjects, local prior records and the entire previously selected 160. The second panel also excludes the first 192 by patient and waveform. Use folds 1–8 for candidate development. Both panels are fold 10 within one archive. The historical 160 contribute no fresh observations.

[CDC 2007–08 MCQ160F](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2007/DataFiles/MCQ_E.htm) plus DEMO, BPQ and BMX were obtained and pinned. Join unique SEQN, examined adults 20–80, yes/no response. Zero shared survey keys with 2015–16 or 2017–18. No persistent cross-cycle identity. Results describe unweighted respondents, without survey-design inference. They cannot establish incident stroke risk.

## Eight unresolved data contracts

No compatible authorized cohort was obtained for any of the following. Each remains BLOCKED.

* 6. The checkpoint order is NORM, MI, STTC, CD, HYP. A 48-person SCP superclass probe cannot exclude training contamination. Require exact training patient IDs, transforms and independently labeled five-output records. The open [MIMIC-IV-ECG waveforms](https://physionet.org/content/mimic-iv-ecg/1.0/) do not supply that verified target mapping.
* 7. Require authorized same-encounter timing and linkage across ECG, CXR, tabular data and adjudicated outcomes. Open ECG access alone supplies no such linked extract. Reject positional joins.
* 12. Obtain adjudicated ADR severity and exposed non-events under equivalent follow-up. [FDA reports](https://open.fda.gov/apis/drug/event/) lack a reliable control denominator.
* 13. Obtain concurrent doses, actual overlapping intervals, independent interaction presence and separate severity grades. Synthetic graph scores cannot validate themselves.
* 14. Define treatment start and change dates, baseline covariates, response window, censoring and longitudinal adjudication. Exclude post-index predictors.
* 15. Match age, fever, cough, dyspnea, oxygen saturation, chest pain, smoking, immunocompromise, WBC and CRP at presentation to independently adjudicated pneumonia. Image-only labels cannot supply this record.
* 17. Proposed redevelopment protocol uses hourly landmarks after six hours of observation, preceding six hours of available measurements, independently adjudicated onset in the next six hours and no event through the landmark. Exclude unobserved horizons, record missingness and reporting delays, group by patient and site, and count false alerts per patient-day. [Challenge labels](https://archive.physionet.org/challenge/2019/) and incomplete history cannot validate the static synthetic release target.
* 18. Proposed redevelopment protocol indexes the first verified stroke-free encounter. Use only predictors known then, adjudicate first incident stroke within one year, capture death, loss and follow-up end, and distinguish censoring from non-events. No such linked cohort is present.

Proposed horizons require independent review before use. Neither protocol was retroactively assigned to an existing model.
