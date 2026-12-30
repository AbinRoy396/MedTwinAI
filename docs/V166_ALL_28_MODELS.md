# v1.6.6 original model cards

Scores are fractions. Candidate CV uses separate development rows. Swiss and VA results are site replays with unknown patient overlap. A dash indicates unavailable or undefined. The two contaminated Cleveland scores and the release ECG probe are excluded. See fresh_model_results.json for full contracts, sample counts, thresholds, intervals and overlap checks.

| # | Model | Fresh accuracy | Sensitivity | Specificity | Precision | F1 | AUROC | Candidate accuracy | Independent evidence | Status |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | release:ckd_model.joblib | 0.620 | 0.992 | 0.000 | 0.623 | 0.765 | 0.327 | 0.997 CV | https://archive.ics.uci.edu/static/public/336/data.csv N=400 subjects=unknown | FAIL |
| 2 | release:ckd_public.joblib | 0.990 | 0.984 | 1.000 | 1.000 | 0.992 | 1.000 | — | https://archive.ics.uci.edu/static/public/336/data.csv N=100 subjects=unknown | PASS |
| 3 | release:cxr_model_chexpert.pt | 0.572 | 0.429 | 0.571 | — | 0.146 | 0.476 | — | CheXpert v1.0 N=234 subjects=200 | FAIL |
| 4 | release:diabetes_model.joblib | 0.349 | 1.000 | 0.000 | 0.349 | 0.517 | 0.536 | 0.753 CV | https://openml.org/data/v1/download/37/diabetes.arff N=768 subjects=unknown | FAIL |
| 5 | release:diabetes_public.joblib | 0.719 | 0.776 | 0.688 | 0.571 | 0.658 | 0.824 | — | https://openml.org/data/v1/download/37/diabetes.arff N=192 subjects=unknown | PASS |
| 6 | release:ecg_model_ptbxl.pt | — | — | — | — | — | — | — | Blocked | BLOCKED |
| 7 | release:fusion_model_gbdt.joblib | — | — | — | — | — | — | — | Blocked | BLOCKED |
| 8 | release:heart_disease_benchmark.joblib | 0.802 | 0.762 | 0.824 | 0.708 | 0.734 | 0.835 | — | https://archive.ics.uci.edu/ml/machine-learning-databases/heart-disease/processed.hungarian.data N=293 subjects=unknown | PASS |
| 9 | release:heart_disease_model.joblib | 0.634 / 0.657 | 0.643 / 0.633 | 0.500 / 0.725 | 0.949 / 0.869 | 0.767 / 0.732 | 0.732 / 0.731 | 0.756 / 0.763 | Swiss / VA 123 / 198 | FAIL |
| 10 | release:liver_disease_model.joblib | 0.286 | 0.000 | 1.000 | — | 0.000 | 0.612 | 0.619 CV | https://archive.ics.uci.edu/static/public/225/data.csv N=583 subjects=unknown | FAIL |
| 11 | release:liver_disease_public.joblib | 0.671 | 0.578 | 0.902 | 0.937 | 0.715 | 0.752 | — | https://archive.ics.uci.edu/static/public/225/data.csv N=143 subjects=unknown | PASS |
| 12 | release:medication_adr_model.joblib | — | — | — | — | — | — | — | Blocked | BLOCKED |
| 13 | release:medication_ddi_model.joblib | — | — | — | — | — | — | — | Blocked | BLOCKED |
| 14 | release:medication_outcome_model.joblib | — | — | — | — | — | — | — | Blocked | BLOCKED |
| 15 | release:pneumonia_model.joblib | — | — | — | — | — | — | — | Blocked | BLOCKED |
| 16 | release:pneumonia_public.joblib | 0.873 | 0.974 | 0.705 | 0.846 | 0.906 | 0.924 | — | PneumoniaMNIST 28 N=624 subjects=unknown | PASS |
| 17 | release:sepsis_model.joblib | — | — | — | — | — | — | — | Blocked | BLOCKED |
| 18 | release:stroke_model.joblib | — | — | — | — | — | — | — | Blocked | BLOCKED |
| 19 | release:tabular_model_hgb.joblib | 0.585 / 0.571 | 0.591 / 0.490 | 0.500 / 0.804 | 0.944 / 0.878 | 0.727 / 0.629 | 0.674 / 0.711 | 0.756 / 0.763 | Swiss / VA 123 / 198 | FAIL |
| 20 | research-v15:sepsis | 0.816 | 0.429 | 0.819 | 0.013 | 0.024 | 0.719 | — | PhysioNet 2019 B N=1313 subjects=1313 | PASS |
| 21 | research-v15:stroke | 0.624 | 0.783 | 0.617 | 0.081 | 0.147 | 0.751 | — | NHANES 2015-16 N=1109 subjects=1109 | PASS |
| 22 | research:phase22-ckd-extratrees | 0.970 | 0.952 | 1.000 | 1.000 | 0.975 | 1.000 | — | UCI Chronic Kidney Disease N=100 subjects=unknown | PASS |
| 23 | research:phase22-diabetes-529-extratrees | 0.829 | 0.955 | 0.605 | 0.810 | 0.877 | 0.958 | — | UCI Early Stage Diabetes Risk Prediction N=105 subjects=unknown | PASS |
| 24 | research:phase22-ilpd-extratrees | 0.762 | 0.804 | 0.659 | 0.854 | 0.828 | 0.781 | — | UCI Indian Liver Patient Dataset N=143 subjects=unknown | PASS |
| 25 | research:phase22-pneumoniamnist-cxr | 0.835 | 0.966 | 0.645 | 0.798 | 0.874 | 0.915 | — | PneumoniaMNIST 28 N=449 subjects=unknown | PASS |
| 26 | research:phase22-ptbxl-ecg | 0.708 | 0.583 | 0.833 | 0.778 | 0.667 | 0.781 | — | PTB-XL 1.0.3 N=48 subjects=48 | PASS |
| 27 | research:sepsis_research_v1 | 0.848 | 0.364 | 0.854 | 0.027 | 0.051 | 0.638 | — | PhysioNet 2019 hours <=48 N=12615 subjects=360 | PASS |
| 28 | research:stroke_status_research_v1 | 0.848 | 0.360 | 0.864 | 0.080 | 0.131 | 0.816 | — | NHANES 2017-18 N=785 subjects=785 | PASS |
