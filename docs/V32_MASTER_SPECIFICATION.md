# V3.2 core ML protocol

Baseline f1b3cae. Preserve all weights, thresholds, original decisions and withholding. No restricted data. Development only. Reuse V3.1 exclusions and folds. No endpoint substitutions.

Before scoring, fix a three-arm library (robust regularized logistic, class-weighted forest, histogram boosting). Compare single arms, equal mean, inner out-of-fold logistic calibration of mean. Use .50 and a separate inner threshold maximizing sensitivity subject to specificity >= .75. This is a development tradeoff, never an acceptance criterion. Assess ablation and grouped perturbation. Paired comparisons against robust logistic. No selection based on survey cycle L.

Train a compact multiscale ECG CNN with lead dropout. Fixed eight epochs, five prior folds. Probe aVR loss and baseline wander. Test exposed image classifier sensitivity to contrast and reduced resolution. Compare causal exponential alert smoothing against V3.1 control. No confirmation tuning.

- V32-1 COMPLETE MODEL VIABILITY ASSESSMENT
- V32-2 ADVANCED DATA QUALITY ENGINEERING
- V32-3 FEATURE ENGINEERING AND SELECTION
- V32-4 ADVANCED MACHINE LEARNING BENCHMARK
- V32-5 HYPERPARAMETER OPTIMIZATION
- V32-6 CLASS IMBALANCE AND THRESHOLD ENGINEERING
- V32-7 STROKE MODEL RECONSTRUCTION
- V32-8 LIVER DISEASE MODEL RECONSTRUCTION
- V32-9 DIABETES MODEL IMPROVEMENT
- V32-10 CKD GENERALIZATION AND LEAKAGE INVESTIGATION
- V32-11 HEART DISEASE MODEL ADVANCEMENT
- V32-12 ECG DEEP LEARNING RECONSTRUCTION
- V32-13 MEDICAL IMAGING AI ADVANCEMENT
- V32-14 SEPSIS TEMPORAL INTELLIGENCE
- V32-15 MEDICATION AI RECONSTRUCTION
- V32-16 ADVANCED ENSEMBLE AND CALIBRATION SYSTEM
- V32-17 DIGITAL TWIN INTELLIGENCE
- V32-18 MULTIMODAL MACHINE LEARNING
- V32-19 ADVANCED EXPLAINABLE AI AND UNCERTAINTY
- V32-20 GENUINE EXTERNAL DATASET DISCOVERY
- V32-21 INDEPENDENT VALIDATION
- V32-22 ADVANCED STATISTICAL EVALUATION
- V32-23 MLOPS AND MODEL LIFECYCLE
- V32-24 GPU PERFORMANCE AND REPRODUCIBILITY
- V32-25 BACKEND ML SERVICE IMPROVEMENT
- V32-26 FINAL MODEL SELECTION AND QUALITY AUDIT
