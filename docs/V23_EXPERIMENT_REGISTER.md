# V2.3 registered studies

Before fitting, retain V2.2 originals and v167 criteria. No confirmation testing. Use one checksum-verified MIMIC recording per subject for engineering only, first 12 eligible pairs from the first 64 KiB of the source manifest. Never label from machine reports.

Test dependence on aVR using fixed five-fold PTB-XL development splits and paired identical noise augmentation with or without random lead loss. Keep threshold .34. Assess clean and masked ranking and errors. Missing channels still require abstention. Test framing shortcuts with rim-only versus interior features on PneumoniaMNIST development data. Test missingness-only discrimination and nested calibration with development folds only. Compare persistence against hourly sepsis alerts using validation stays. No new clinical thresholds.

## Execution
Completed registered probes in b079cf1. [Development comparisons](V23_CANDIDATE_RESULTS.md), [temporal counts](V23_SEPSIS_STROKE.md) and [external intake](V23_ECG_VALIDATION.md). No tuning on confirmation evidence. Precision check used archived inputs for device consistency only.
