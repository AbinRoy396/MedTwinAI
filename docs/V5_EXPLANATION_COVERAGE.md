# Original model explanation coverage

All 28 originals have historical masking probes. These use synthetic estimator inputs. Four currently served tabular benchmark contracts have reference-substitution explanations. Model 16 adds an image reference explanation API and exact pixel contributions on exposed development images. Models 17 and 18 expose fixed synthetic example reference substitutions for their existing demo contracts. Historical synthetic probes establish numerical behavior only. No explanation establishes medical causation or localization.

ID | Artifact | Methods | Interface | Technical status
--- | --- | --- | --- | ---
1 | release:ckd_model.joblib | synthetic estimator-space masking, synthetic permutation Shapley | offline research only | PASS
2 | release:ckd_public.joblib | synthetic estimator-space masking, synthetic permutation Shapley, frozen training reference substitution | /explain | PASS
3 | release:cxr_model_chexpert.pt | synthetic estimator-space masking | offline research only | PASS
4 | release:diabetes_model.joblib | synthetic estimator-space masking, synthetic permutation Shapley | offline research only | PASS
5 | release:diabetes_public.joblib | synthetic estimator-space masking, synthetic permutation Shapley, frozen training reference substitution | /explain | PASS
6 | release:ecg_model_ptbxl.pt | synthetic estimator-space masking | offline research only | PASS
7 | release:fusion_model_gbdt.joblib | synthetic estimator-space masking | offline research only | PASS
8 | release:heart_disease_benchmark.joblib | synthetic estimator-space masking, synthetic permutation Shapley, frozen training reference substitution | /explain | PASS
9 | release:heart_disease_model.joblib | synthetic estimator-space masking, synthetic permutation Shapley | offline research only | PASS
10 | release:liver_disease_model.joblib | synthetic estimator-space masking, synthetic permutation Shapley | offline research only | PASS
11 | release:liver_disease_public.joblib | synthetic estimator-space masking, synthetic permutation Shapley, frozen training reference substitution | /explain | PASS
12 | release:medication_adr_model.joblib | synthetic estimator-space masking | offline research only | BLOCKED
13 | release:medication_ddi_model.joblib | synthetic estimator-space masking | offline research only | BLOCKED
14 | release:medication_outcome_model.joblib | synthetic estimator-space masking | offline research only | BLOCKED
15 | release:pneumonia_model.joblib | synthetic estimator-space masking, synthetic permutation Shapley | offline research only | PASS
16 | release:pneumonia_public.joblib | synthetic estimator-space masking, exposed image linear log-odds contributions | /explain | PASS
17 | release:sepsis_model.joblib | synthetic estimator-space masking, synthetic permutation Shapley, synthetic example reference substitution | /explain | PASS
18 | release:stroke_model.joblib | synthetic estimator-space masking, synthetic permutation Shapley, synthetic example reference substitution | /explain | PASS
19 | release:tabular_model_hgb.joblib | synthetic estimator-space masking, synthetic permutation Shapley | offline research only | PASS
20 | research-v15:sepsis | synthetic estimator-space masking, synthetic permutation Shapley | offline research only | PASS
21 | research-v15:stroke | synthetic estimator-space masking, synthetic permutation Shapley | offline research only | PASS
22 | research:phase22-ckd-extratrees | synthetic estimator-space masking, synthetic permutation Shapley | offline research only | PASS
23 | research:phase22-diabetes-529-extratrees | synthetic estimator-space masking, synthetic permutation Shapley | offline research only | PASS
24 | research:phase22-ilpd-extratrees | synthetic estimator-space masking, synthetic permutation Shapley | offline research only | PASS
25 | research:phase22-pneumoniamnist-cxr | synthetic estimator-space masking, synthetic integrated gradients, exposed image Grad-CAM and integrated gradients | offline research only | PASS
26 | research:phase22-ptbxl-ecg | synthetic estimator-space masking, synthetic integrated gradients | offline research only | PASS
27 | research:sepsis_research_v1 | synthetic estimator-space masking, synthetic permutation Shapley | offline research only | PASS
28 | research:stroke_status_research_v1 | synthetic estimator-space masking, synthetic permutation Shapley | offline research only | PASS
