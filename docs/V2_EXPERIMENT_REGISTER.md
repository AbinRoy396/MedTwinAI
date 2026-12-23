# V2 experiment register

All experiments use existing research-only evidence. Parent hashes and cohort provenance are in [replay](../ai/evaluation/v2/replay.json), [exposure](../ai/evaluation/v2/data.json) and the [model matrix](V2_MODEL_STATUS.md). See [protocol](V2_MASTER_PROGRESS.md) and [commands](V2_REPRODUCIBILITY.md).

ID | Parent | Research question and result | Decision
---|---|---|---
V2-REPLAY | 1-28 | Clean CPU environment reproduced 28 loads and 21 prediction sets, including the unverified probe for 6. All 21 had identical decisions. Seven remain load-only. | Only 20 usable historical benchmarks
V2-Q | 2,5,8,16,22,24 | Six numerical qualifiers reproduced, still missing keys. [Duplicate analysis](V2_DATASET_REGISTER.md) | No confirmation
V2-T1,T10 | 1,10 | [Feature, missingness and permutation controls](V2_STUDIES.md) | Renal shortcuts unresolved and liver log transform failed to improve ranking
V2-D | 4,9 | Extra Trees probability calibration and missing predictor challenge below | Development only
V2-E26 | 26 | [ECG errors and perturbations](V2_STUDIES.md). Quality screen rejected one of 45 misses | Sensitivity inadequate
V2-I25 | 25 | [CNN Grad-CAM and border stress](V2_STUDIES.md). 38 additional false alarms | No causal inference
V2-P | 27 | [Device precision](../ai/evaluation/v2/precision.json). Three float32 decisions differed, zero at float64 | Preserve checkpoint, prohibit interchangeability claims
V2-S | 21,28 | [Survey age analysis](../ai/evaluation/v170/prior_stroke.json) and candidate risk coverage | Prior status only. No new persons
V2-H | 22-24 | [Reduction order](../ai/evaluation/v2/reduction.json). Five runs with two workers produced five hashes each, one worker produced one per model | Use serial offline checks for strict repeatability
V2-C and V2-R | multiple | [Weighted F1 and calibration](../ai/evaluation/v2/matrix.json). Joint logistic intercept and slope on logit scores clipped to [0.000001,0.999999]. Null for constant scores, separation or failed fit | Descriptive only, no fitted coefficients applied
V2-W | simulator | [Observation availability and history](V2_TWIN.md) | Synthetic workflow evidence only

## V2-D development study

Can probability calibration improve Brier loss without new architectures? Earlier mixed-model nested selection reached 75.69% and 82.84% accuracy. No established coding fix or keyed confirmation data. Inspected glucose missingness and dependence on thal during development. A calibration map requires training predictions held out from the estimator. Use five stratified profile-grouped development folds, four inner folds for sigmoid calibration (logit input, logistic C=1), seed 170. Fit preprocessing inside each training fold with mean imputation, indicators and scaling. Balanced Extra Trees with 120 trees and minimum leaf 3. Report fixed threshold .5, no threshold optimization. Compare half and full training, calibrate only full training and mask the highest-ranked original predictor from training importance. Fold estimators were transient, no production candidate. Budget minutes of CPU. Source hashes, features, selections, elapsed time, confusion matrices, calibration bins and conditional intervals are in [development.json](../ai/evaluation/v2/development.json).

Source | Half-training AUROC | Full AUROC | Calibrated AUROC | Raw to calibrated accuracy | Raw to calibrated Brier | Masked AUROC
---|---|---|---|---|---|---
Pima | .8292 | .8421 | .8397 | .7674 to .7674 | .1681 to .1527 | .7549 without glucose
Cleveland | .9018 | .9094 | .9079 | .8317 to .8383 | .1254 to .1189 | .8992 without thal

Both Brier estimates improved while pooled ranking declined slightly. These comparisons reuse development folds. No inference of superiority over the earlier nested model selection. Importance is descriptive and can be biased by correlated predictors. Require new keyed sites before selection for external testing.

![Out-of-fold calibration and exposed risk coverage](../ai/evaluation/v2/reliability.svg)

Left and middle show mean scores against observed proportions in occupied bins. Right shows retained error across four margins around frozen cutoffs. Repeated sepsis hours are correlated. The curves do not specify a safe abstention rule.

## Precision and burden

On the same 360 stays and 12,615 hours, the 27 challenger at .094 changed three negative-hour calls between CPU and CUDA float32. The maximum CPU distance from cutoff among the three was .000003055. CPU float32 matched CPU float64 calls. CUDA float64 also matched those calls within maximum score difference 1.12e-16. No automatic correction. Median warm batch time over ten runs including output transfer was 7.87 ms CPU float32, .59 ms GPU float32 and 5.37 ms GPU float64. Peak allocated GPU memory was about 63.4 MB for float32. These timings exclude preprocessing and startup. Float64 agreement does not remedy the recorded 2.00 false alerts per patient-day or establish onset timing. Retain the failure and require independent timing adjudication.

Only 22, 23 and 24 had different score values in the clean CPU replay. Maximum absolute difference was 2.23e-16 or less. The controlled thread experiment changed in-memory job counts only. Equal decisions do not imply identical model binaries.
