# Phase 23 sepsis model status

**Status: blocked for real-cohort training/evaluation; no training was performed.**

The active registry still identifies the existing sepsis artifact as a `synthetic_demo`. Its outputs and stored synthetic metrics are not evidence of clinical predictive performance. No real sepsis cohort was present in the Phase 22 data directories, and no Phase 23 dataset was acquired.

The PhysioNet/Computing in Cardiology 2019 challenge is a relevant candidate: the official page reports 40,336 subjects and a 42 MB training set; its release license is ODbL. The challenge label timing is shifted six hours relative to onset, so a valid experiment would need a precise prediction landmark, observation window, alert horizon, exclusion of post-onset inputs, patient-grouped split, handling of repeated hourly rows, and patient-level metrics. None was implemented or tested here.

The data release is small enough by size alone to fit the task's automated-download cap, but size is not sufficient permission. No download was started because Phase 23 was a verification phase and an exact leakage-safe target and feature policy were not yet locked. There is no held-out accuracy, AUROC, AUPRC, sensitivity, specificity, checkpoint, or real clinical inference endpoint to report.

**Next step:** approve a versioned protocol and ODbL-compliant attribution/share-alike handling before acquisition and experiment design. Do not replace the synthetic demo model with a clinical claim.
