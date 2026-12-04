# Phase 23 stroke-risk model status

**Status: blocked for longitudinal risk training; no training was performed.**

The current registered `stroke-risk` estimator remains marked `synthetic_demo`. It has no evaluated patient cohort and cannot support incident-stroke risk, prognosis, or treatment decisions. A cross-sectional classification label would not substitute for a future-event endpoint.

BioLINCC's official [ARIC study page](https://biolincc.nhlbi.nih.gov/studies/aric/) describes a prospective cohort of 15,792 people and stroke-event follow-up through 2023. Researchers must register and submit a data request. No ARIC files or approval were available, and no request or download was made.

No test accuracy, AUROC, AUPRC, follow-up performance, or trained artifact exists for Phase 23. Required future design includes incident event definition, baseline/index date, censoring, competing risks, temporal feature cutoffs, subject-level splitting, outcome ascertainment, and an external or later-time evaluation.

**Next step:** obtain authorized access and a reviewed incident-stroke protocol. Do not describe synthetic scores or prevalent stroke classification as future-risk prediction.
