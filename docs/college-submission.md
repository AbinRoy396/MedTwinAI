# College Demo and Viva Pack

## Five-minute synthetic patient journey

1. Start the Compose stack and open the dashboard. Import the sample encounter for `pt-1001`; use only synthetic data.
2. Select `A. Smith`, choose the heart-disease example, and run the prediction. Point out the dataset/model warning, selected operating threshold, feature contributors, and pending clinician review.
3. In **Check a proposed medication**, enter `penicillin`. The synthetic record has a matching allergy entry; show the match and any recorded reaction history. The name is not catalog-covered, so no drug-specific risk or interaction result is presented.
4. Save the clinician review and confirm the review and allergy check appear in the selected patient's activity.
5. Export the twin JSON. Trace patient assignment, measurement timestamps and source, allergy status/reactions, medication history, prediction inputs/model version/threshold, and review in the export.

The Playwright demo in `frontend/e2e/demo.spec.ts` exercises this workflow along with a separate warfarin/amoxicillin interaction example and patient switching.

## Architecture

```mermaid
flowchart LR
  Browser[Next.js dashboard] -->|HTTP and session cookie| API[FastAPI API]
  API --> Access[Workspace roles, assignments, audit]
  API --> Timeline[Digital-twin timeline and import]
  API --> Rules[Versioned medication catalog and rules]
  API --> Models[Research models and synthetic demos]
  Timeline --> Store[(PostgreSQL in Compose)]
  Timeline --> Json[(Local JSON for standalone demo)]
  API --> Review[Clinician review and export]
  Review --> Timeline
  Models --> Registry[Model registry, cards, and evaluation reports]
```

The optional workspace is for local synthetic data only. The architecture is a prototype and is not a production clinical deployment design.

## Results at a glance

The research benchmarks below describe their named public dataset/split only; the rows are not comparable as a model ranking.

| Model | Dataset/evaluation | ROC-AUC | Brier | Evidence status |
| --- | --- | ---: | ---: | --- |
| Heart disease | UCI Cleveland five-fold out-of-fold | 0.841 | 0.160 | Public-data research; other source sites are reported separately |
| Diabetes | OpenML Pima stratified holdout | 0.824 | 0.170 | Public-data research; external compatible validation unavailable |
| CKD | UCI CKD stratified holdout | 1.000 | 0.009 | Public-data research; suspiciously high and at risk of target-adjacent leakage |
| Liver disease | UCI ILPD stratified holdout | 0.752 | 0.173 | Public-data research; false-positive burden is high |
| Pneumonia | PneumoniaMNIST published test split | 0.924 | 0.123 | Public-data research; low-resolution pediatric images |
| Stroke risk, sepsis | Synthetic data | Not presented as clinical evidence | Not presented as clinical evidence | Workflow-only synthetic demos |

Use the current generated reports as the source of truth for thresholds, confusion matrices, precision/recall/F1, calibration, uncertainty, baselines, and error patterns. The numbers above are a compact summary, not a release claim.

## Limitations

- None of the prediction models is clinically validated. The historical dataset labels do not establish an intended-use target, prediction horizon, or clinical utility.
- A strong internal metric does not establish generalization; the CKD benchmark needs a temporal feature audit and independent validation.
- The diabetes cohort is population-specific. The liver cohort has a substantial false-positive burden. PneumoniaMNIST is low resolution and pediatric.
- Medication findings are limited to deterministic prototype rules and catalog aliases. Unknown allergy status is not equivalent to no known allergies; class cross-reactivity is not inferred.
- The longitudinal simulation is a stochastic mean-reversion assumption, not a causal or patient-calibrated forecast.
- Compose authentication and auditing demonstrate local workflow controls only; they do not replace institutional identity, privacy, security, or governance review.

## Viva notes

- **What is the twin?** A provenance-aware, persisted demo timeline that associates measurements, medication events, encounters, predictions, and reviews with a patient ID. It is not a physiological model of a real patient.
- **Why separate public research models from synthetic models?** A public dataset can support a research benchmark, while synthetic data can only demonstrate the workflow. Registry status prevents the latter being mistaken for clinical evidence.
- **How is the threshold chosen?** From training-only out-of-fold probabilities; final held-out evaluation data do not select it. Site holdouts for the heart benchmark remain untouched by threshold selection.
- **What does an allergy "no match" mean?** Only that no exact name or listed catalog alias matched. It does not rule out class cross-reactivity or undocumented reactions.
- **What would clinical release require?** A prespecified intended use and target, approved representative cohort, leakage and subgroup audits, external validation, calibration and uncertainty analysis, governance approval, and production-grade security/privacy controls.

## Release checklist

Run the clean-checkout commands in the [README](../README.md), require the `MVP checks` GitHub Actions workflow to pass, and review the generated evaluation reports. Tag only the exact commit whose CI run passed. The local environment for this task did not have Docker, so Compose/PostgreSQL and backup/restore verification remains a release gate rather than a completed check.
