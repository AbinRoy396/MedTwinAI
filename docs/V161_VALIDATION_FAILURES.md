# v1.6.1 unresolved blockers

1. **release:ckd_model.joblib** — Synthetic-demo HGB checkpoint; embedded metrics only. No original held-out rows, labels, split manifest, or independent prediction vector. Releasing the synthetic training cohort would still not establish an independent holdout.
   - Required: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
2. **release:cxr_model_chexpert.pt** — Strict checkpoint load succeeds, but CheXpert image files and patient-level held-out manifest are not present locally. The available PneumoniaMNIST research checkpoint is a different artifact and cannot substitute.
   - Required: Obtain authorized CheXpert images plus the original patient-level split IDs and preprocessing manifest; run duplicate screening and replay the exact saved checkpoint.
3. **release:diabetes_model.joblib** — Synthetic-demo HGB checkpoint; no original held-out cohort, labels, or split manifest. Public Pima is a different population and does not match this saved feature schema/provenance.
   - Required: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
4. **release:ecg_model_ptbxl.pt** — Checkpoint loads strictly; the matching original PTB-XL held-out record IDs and split manifest for this release checkpoint are absent. Phase 22 ECG is a distinct checkpoint and split.
   - Required: Recover authorized PTB-XL record IDs, patient-level split manifest, and exact signal preprocessing used for this checkpoint; replay by patient, not record.
5. **release:fusion_model_gbdt.joblib** — Artifact has tabular/ECG/CXR feature dimensions but no aligned original multimodal holdout, labels, or fusion preprocessing/split manifest.
   - Required: Recover aligned held-out multimodal feature vectors, labels, preprocessing version, subject-level split IDs, and output semantics.
6. **release:heart_disease_model.joblib** — Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. Public heart benchmark validates a different artifact only.
   - Required: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
7. **release:liver_disease_model.joblib** — Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. Public ILPD replay validates the separate public classifier only.
   - Required: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
8. **release:medication_adr_model.joblib** — Original training source is seeded synthetic cohort generation in ai/medication/medication_ml.py; no independent labeled ADR cases or held-out records. Requires governed, independently adjudicated medication cohort.
   - Required: Supply a governed independent cohort with adjudicated labels/reference standards, patient/group split IDs, provenance and feature mapping; assess false negatives and coverage.
9. **release:medication_ddi_model.joblib** — Original training source is seeded synthetic cohort generation; no independent labeled DDI cases, serious-interaction standard, or held-out records. Requires independently adjudicated interaction cohort.
   - Required: Supply a governed independent cohort with adjudicated labels/reference standards, patient/group split IDs, provenance and feature mapping; assess false negatives and coverage.
10. **release:medication_outcome_model.joblib** — Original training source is seeded synthetic cohort generation; no independent treatment outcome cohort or held-out records. Requires governed longitudinal treatment/outcome labels.
   - Required: Supply a governed independent cohort with adjudicated labels/reference standards, patient/group split IDs, provenance and feature mapping; assess false negatives and coverage.
11. **release:pneumonia_model.joblib** — Synthetic-demo tabular checkpoint; no original held-out rows/labels/split. PneumoniaMNIST is image data and a distinct public artifact, so cannot validate this model.
   - Required: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
12. **release:sepsis_model.joblib** — Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. v1.5/Phase 25 sepsis models are distinct saved artifacts and tasks.
   - Required: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
13. **release:stroke_model.joblib** — Synthetic-demo HGB checkpoint; no original held-out rows, labels, or split manifest. v1.5 NHANES model is a distinct artifact/task and cannot substitute.
   - Required: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.
14. **release:tabular_model_hgb.joblib** — HGB artifact has a feature schema but no task identity, original labels, held-out inputs, split manifest, or associated prediction vector. Public heart/tabular benchmarks are distinct artifacts.
   - Required: Recover the exact original holdout and its provenance/split manifest, or obtain a new approved independent cohort and clearly treat evaluation as external validation of this exact artifact.

Additional non-model blockers: the medication and Digital Twin evaluations are synthetic conformance experiments, not clinically grounded evaluation. Release ECG/CXR patient split and duplicate checks remain unavailable. Stroke candidate fails the release acceptance rule. Historical suite skips still apply; see final audit.
