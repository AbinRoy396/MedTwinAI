# Heart-Risk Model Scope (v1)

## Purpose

MedTwinAI v1 is a clinical decision-support prototype that estimates the likelihood of the **heart-disease target label supplied by the training dataset** from a structured patient risk profile. It is designed to help a clinician prioritize review; it does not diagnose heart disease, set treatment, or replace clinical judgement.

## Intended users and use

- **Primary user:** a trained clinician reviewing an adult patient profile.
- **Permitted use:** demonstration, research, and supervised risk-review support.
- **Required action:** every result requires clinician review before it can influence a care decision.
- **Population:** adults represented by the selected training and evaluation datasets. The model must not be used for populations that were not evaluated.

## Prediction target

| Item | Definition |
| --- | --- |
| Condition | Heart disease / cardiac-risk outcome as explicitly labelled by the chosen dataset |
| Unit of prediction | One structured patient assessment |
| Output | Calibrated risk probability, risk category, uncertainty/confidence signal, contributors, and warnings |
| Prediction horizon | Dataset-dependent; do not claim a future-time horizon unless the final dataset defines and supports one |

The final dataset card must state the exact target column, its positive class, label source, and whether it represents diagnosis, disease presence, or another outcome. The current prototype labels (`Low Risk` / `High Risk`) are placeholders and are not clinically validated.

## Initial candidate inputs

The first model should use only features available in the chosen dataset and reliably obtainable at assessment time. Candidate inputs include age, sex where ethically justified, blood pressure, cholesterol, glucose, body-mass index, smoking, exercise, and family-history indicators. Feature names, units, valid ranges, source, missingness, and clinical rationale must be documented before training.

## Exclusions and safety boundaries

The model must not be used for emergency triage, autonomous diagnosis, medication recommendations, or real patient care. It must not infer missing clinical facts or use protected attributes as shortcuts. A prediction must show a warning when inputs are missing, outside the model's supported range, or materially unlike the training data.

## Success criteria for candidate models

1. Evaluate on a held-out test set that was not used to select hyperparameters.
2. Report ROC-AUC, precision, recall, F1, confusion matrix, calibration curve, and confidence intervals where feasible.
3. Choose the operating threshold deliberately; prioritize sensitivity to high-risk cases while documenting false-positive burden.
4. Compare performance and calibration across available, ethically appropriate demographic groups.
5. Produce global and per-prediction explanations that match the trained model.
6. Publish a model card before integration.

## Data governance

Use only datasets whose licence and access terms permit this educational/research use. Do not commit raw patient-level data, credentials, or restricted files. Record provenance, version, licence, preprocessing decisions, and known demographic/collection biases in the dataset card.

## Acceptance gate for Phase 1

Phase 1 is complete when this scope is agreed by the team and the next phase selects a dataset that can satisfy these requirements. No model may be described as clinically validated until it passes the documented evaluation and governance checks.
