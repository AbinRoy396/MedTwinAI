# Medication safety baseline • 15 December 2026

Started from a clean, fast-forward checked main at v1.3.0 (e3e20ea88f38a76590c9fff6b566eb8ad6db82ae). Created feature/v14-medication-safety before editing.

## What is present

- backend/app/medication_reference.py and medication_expansion.py contain ten selected US product entries plus partner aliases. Set IDs identify label families. Product resolution checks recorded strength, route and dosage form. Independent review is pending.
- safety_store.read_chart reconstructs a dated, explicitly synthetic chart. safety_rules.evaluate checks overlapping courses, selected interactions, allergy and condition matches, measurement quality and missing evidence. The engine returns positive findings and unknowns. It has no explicit endpoint-specific negative classifier. The benchmark uses this exact function and ingredient resolver from the chart workflow.
- The separate legacy path in ai/medication/medication_module.py and frontend/app/medication-check.tsx handles catalog scores and saved checks. Other workflows reconcile medication records. Results for the chart rules cannot be extrapolated to those paths.
- Migration 013 stores medication evidence. The FastAPI workspace enforces session, assignment and scope checks. The v1.3 ECG routes provide a patient transaction, grant recheck and audit pattern. The Next dashboard keys panels by patient. These are integration points for separate hypothetical analyses.
- Existing test_safety*, test_medication_reference and reconciliation tests exercise rule behavior. docs/evaluation_reports/medication_rules.md describes 13 synthetic software scenarios with two expected interaction positives. No independent clinical accuracy follows from them.

## Decision

Retain the existing workflow. Add a bounded, separately identified reference comparison in the clinician dashboard with historical evidence snapshots. Evaluate the original engine before changing any decisions. Unrecognized terms and missing pair evidence must remain visible. A negative requires a documented study endpoint.

The cohort report ai/models/medication_real_cohort_report.json explicitly identifies synthetic fallback. Course dates, dose schedules and follow-up observations can be missing. No authorized independent longitudinal exposure cohort with adjudicated outcomes, confounders, adherence, licensing, pre-exposure cutoffs or patient-level temporal validation was established. No personalized response model, causal effect, MAE, RMSE or calibration estimate is justified. Future research needs those data, missingness analysis and a no-change comparator.
