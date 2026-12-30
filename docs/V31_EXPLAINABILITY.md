# V3.1 explainability

All 28 repeated probes compare zero masking against deterministic uniform inputs in estimator space. The maximum response is the largest absolute output change across masked units and outputs. Zero change can reflect an inactive synthetic region. For 19 estimators the last output column also received permutation Shapley estimates with 16 paths plus reversals. Split discrepancy compares two halves after pairing reversed orders. Maximum reconstruction residual 1.12e-16 or less. Synthetic probes cannot identify clinical drivers. No Grad-CAM, temporal localization or clinician validation claimed. [Perturbations](../ai/evaluation/v31/probes.json) and [contributions](../ai/evaluation/v31/synthetic_shapley.json).

ID | Artifact | Mask | Units | Maximum response | Shapley split discrepancy
---|---|---|---|---|---
1 | release:ckd_model.joblib | estimator column | 24 | 0.083262 | 0.01668
2 | release:ckd_public.joblib | estimator column | 24 | 0.0 | 0.00000
3 | release:cxr_model_chexpert.pt | image quadrant | 4 | 0.005454 | Not estimated
4 | release:diabetes_model.joblib | estimator column | 8 | 0.006421 | 0.00000
5 | release:diabetes_public.joblib | estimator column | 8 | 9e-06 | 0.00000
6 | release:ecg_model_ptbxl.pt | lead | 12 | 0.026441 | Not estimated
7 | release:fusion_model_gbdt.joblib | contiguous embedding block | 21 | 0.293541 | Not estimated
8 | release:heart_disease_benchmark.joblib | estimator column | 7 | 0.000802 | 0.00002
9 | release:heart_disease_model.joblib | estimator column | 13 | 0.01021 | 0.00706
10 | release:liver_disease_model.joblib | estimator column | 10 | 0.027424 | 0.00115
11 | release:liver_disease_public.joblib | estimator column | 10 | 0.026308 | 0.00023
12 | release:medication_adr_model.joblib | estimator column | 40 | 0.193444 | Not estimated
13 | release:medication_ddi_model.joblib | estimator column | 17 | 0.531429 | Not estimated
14 | release:medication_outcome_model.joblib | estimator column | 40 | 0.131297 | Not estimated
15 | release:pneumonia_model.joblib | estimator column | 10 | 0.044771 | 0.00335
16 | release:pneumonia_public.joblib | image quadrant | 4 | 0.19713 | Not estimated
17 | release:sepsis_model.joblib | estimator column | 10 | 0.018013 | 0.00000
18 | release:stroke_model.joblib | estimator column | 10 | 0.044368 | 0.00015
19 | release:tabular_model_hgb.joblib | estimator column | 13 | 0.202384 | 0.00044
20 | research-v15:sepsis | estimator column | 6 | 0.0 | 0.00000
21 | research-v15:stroke | estimator column | 4 | 0.001006 | 0.00000
22 | research:phase22-ckd-extratrees | estimator column | 24 | 0.019435 | 0.00169
23 | research:phase22-diabetes-529-extratrees | estimator column | 16 | 0.0 | 0.00000
24 | research:phase22-ilpd-extratrees | estimator column | 10 | 0.022442 | 0.00050
25 | research:phase22-pneumoniamnist-cxr | image quadrant | 4 | 0.579667 | Not estimated
26 | research:phase22-ptbxl-ecg | lead | 12 | 0.163866 | Not estimated
27 | research:sepsis_research_v1 | estimator column | 41 | 0.0 | 0.00000
28 | research:stroke_status_research_v1 | estimator column | 4 | 0.001925 | 0.00000

## Integrated gradients on synthetic inputs

[Raw measurements](../ai/evaluation/v31/gradient.json) record zero-reference logit attributions for frozen models 25 and 26. Midpoint integration with 512 steps left absolute residuals below 0.00011. Increasing from 128 to 512 steps changed the attribution vectors by L1 distances of .102 for the radiograph and .023 for ECG on CPU. Absolute masses group the first synthetic input into four quadrants or ten successive one-second windows. These windows complement the earlier lead masks. Neither generated input represents a real patient. Spatial and temporal clinical interpretation remains unverified.
