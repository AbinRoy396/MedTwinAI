# V3.3 dataset acquisition

Two new CC BY 4.0 UCI archives were downloaded and hashed locally. [UCI 857, Risk Factor Prediction of Chronic Kidney Disease](https://archive.ics.uci.edu/dataset/857/risk%2Bfactor%2Bpredic) supports a binned development study. [UCI 519, Heart Failure Clinical Records](https://archive.ics.uci.edu/dataset/519/heart%2Bfailure%2Bclinical%2Brecordst) contains 299 follow-up records with death events. Mortality is incompatible with coronary disease classification. No training on 519.

[Raw schema](../ai/evaluation/v33/sources.json) · [Audited counts and source hashes](../ai/evaluation/v33/eligible_rows.json). Keep archives off Git. Patient identifiers, source overlap and measurement timing remain unresolved.
