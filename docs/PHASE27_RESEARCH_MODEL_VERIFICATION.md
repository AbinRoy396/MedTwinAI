# Phase 27 research model verification

A researcher retrieved all seven entries from `GET /research/models` (200). Each returned `artifact_status: checksum_verified` and `inference_available: false` in the browser profile. Anonymous access was 401 and clinician access 403. The researcher was denied the clinician report (403). Sepsis research scoring was gated (503 `research_disabled`). There were no chart predictions or alert actions in this run.

| Artifact ID | Dataset | Task |
| --- | --- | --- |
| `phase22-ckd-extratrees` | UCI Chronic Kidney Disease | Retrospective CKD benchmark |
| `phase22-diabetes-529-extratrees` | UCI dataset 529 | Diabetes symptom-survey classification |
| `phase22-ptbxl-ecg` | PTB-XL bounded subset | ECG benchmark |
| `phase22-ilpd-extratrees` | UCI Indian Liver Patient Dataset | Liver disease benchmark |
| `phase22-pneumoniamnist-cxr` | PneumoniaMNIST | Pediatric pneumonia image benchmark |
| `sepsis_research_v1` | PhysioNet/CinC Challenge 2019 public subset | Hourly sepsis label classification |
| `stroke_status_research_v1` | CDC/NCHS NHANES 2017–2018 | Prior stroke status |

`future_stroke_risk_research_v1` returned `artifact_status: unavailable`. No threshold, checkpoint or benchmark metric changed. Phase 26 research replay evidence is documented in [the registry report](PHASE26_MODEL_REGISTRY.md). The legacy demo prediction API remains in the source and is separate from the gated catalogue.

All seven checkpoints also reproduced their Phase 26 synthetic scores within `2e-6` in the existing Python environment with Torch. A separate pytest profile executed an enabled, detached HTTP stroke-status inference with the trusted checkpoint. It returned the prior-status task and expected score, rejected invalid modality and oversized input, and left the chart prediction table empty. This profile ran only inside the tests. Phase 27 did not rerun dataset-level benchmark evaluation.

All seven catalogue responses reported `clinical_validation: unestablished`. The historical sepsis pre-onset study reported AUROC .662, AUPRC .0157, precision 1.4%, 9 of 11 eligible patients with at least one detected positive hour, and 3.51 false-alert hours per 24 label-negative observed hours. These retrospective findings leave prospective early-warning performance unverified. [Phase 26 sepsis evaluation](PHASE26_SEPSIS_PREONSET_EVALUATION.md).

