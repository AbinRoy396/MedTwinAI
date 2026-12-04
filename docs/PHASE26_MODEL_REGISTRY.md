# Phase 26 model registry

The existing research registry holds exactly seven evaluated research entries. Each has an external artifact basename and pinned checksum, training framework, architecture, task, dataset release, ordered inputs, preprocessing, validation limitations and held-out metrics. The catalog returns input JSON Schema derived from the actual adapter and an availability check. No external filenames are accepted as input. The future stroke task appears as separately unavailable.

| Model ID | Scientific scope |
| --- | --- |
| phase22-ckd-extratrees | Retrospective UCI CKD classification |
| phase22-diabetes-529-extratrees | UCI 529 symptom survey |
| phase22-ptbxl-ecg | Binary ECG abnormal-record classification |
| phase22-ilpd-extratrees | Retrospective ILPD liver classification |
| phase22-pneumoniamnist-cxr | 28x28 pediatric grayscale benchmark |
| sepsis_research_v1 | Already shifted hourly ICU label through hour 48 |
| stroke_status_research_v1 | Cross-sectional self-reported prior stroke |

All seven pinned checkpoints produced the expected scores in the explicit synthetic replay suite. The clinical registry and active release artifacts were left untouched. Catalogue checksum verification establishes byte identity and not clinical validity or runtime compatibility. A missing or rejected artifact remains unavailable.
