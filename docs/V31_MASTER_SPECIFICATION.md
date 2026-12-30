# V3.1 research edition

From 69e9f0d. Retain original artifacts, acceptance rules and exposure history. No restricted data, deployment or clinical output.

Fixed exploratory protocol before analysis. Reuse five development folds. Compare nested Brier-selected tree ensembles and inner balanced accuracy cutoffs. Test ECG noise augmentation with the plain architecture at 0.5. Use conditional border repair only on flat rims. Retain all adverse results. No promotion.

WORKSTREAM 1 — COMPLETE 28-MODEL FORENSIC AUDIT
============================================================

Perform a model-by-model investigation.

Do not assume model IDs, names or algorithms.

Discover them from the existing registry and artifacts.

For every original model document:

- Model ID.
- Prediction task.
- Algorithm.
- Input features.
- Input units.
- Output classes.
- Training source.
- Training sample size where known.
- Class distribution.
- Missingness.
- Preprocessing.
- Feature engineering.
- Training population.
- Evaluation population.
- Decision threshold.
- Current technical status.
- Current numerical status.
- Independent validation status.
- Failed acceptance criteria.
- Known failure mechanisms.
- Potential recovery strategy.
- Required independent evidence.

Create a root-cause matrix covering all 28 models.

For each failure classify the cause where supported:

- Insufficient training data.
- Poor data quality.
- Population shift.
- Incorrect feature order.
- Incorrect normalization.
- Class imbalance.
- Overfitting.
- Underfitting.
- Data leakage.
- Missingness shortcut.
- Label noise.
- Incorrect threshold.
- Poor calibration.
- Weak feature information.
- Invalid clinical endpoint.
- Missing outcome information.
- Artifact incompatibility.
- Unknown cause.

Do not invent a root cause when evidence is insufficient.

============================================================
WORKSTREAM 2 — RECOVER ALL 14 NUMERICAL FAILURES
============================================================

This is the primary V3.1 objective.

Identify the exact 14 numerical failures dynamically.

For each failed model:

1. Reproduce existing results.
2. Identify the exact failed metrics.
3. Quantify distance from the required thresholds.
4. Inspect confusion matrices.
5. Analyze false-positive patterns.
6. Analyze false-negative patterns.
7. Analyze subgroup performance.
8. Examine preprocessing consistency.
9. Investigate data leakage.
10. Investigate label quality.
11. Determine whether retraining is justified.
12. Develop targeted candidate improvements.
13. Compare candidates under equivalent evaluation conditions.
14. Record statistically supported improvements.
15. Preserve unsuccessful experiments.

Do not perform an uncontrolled search for the highest score.

Prioritize models with scientifically recoverable failure modes.

Create:

docs/V31_FAILURE_RECOVERY_MATRIX.md

Include a separate row for every failed model.

============================================================
WORKSTREAM 3 — ADVANCED MODEL OPTIMIZATION
============================================================

Apply appropriate techniques based on each task.

For tabular classification consider:

- Logistic regression.
- Regularized logistic regression.
- Random forest.
- Extra Trees.
- Gradient boosting.
- XGBoost.
- LightGBM.
- CatBoost.
- Support vector machines.
- Suitable neural networks.

For medical imaging consider:

- Lightweight CNN.
- ResNet.
- DenseNet.
- EfficientNet.
- ConvNeXt where resources permit.

For ECG and time series consider:

- 1D CNN.
- Residual temporal CNN.
- GRU.
- LSTM.
- Temporal convolutional networks.
- Attention-based approaches when justified.

Only use methods compatible with available sample sizes,
prediction targets and computing resources.

Investigate:

- Feature selection.
- Regularization.
- Missing-value imputation.
- Robust scaling.
- Class weighting.
- Balanced sampling.
- Probability calibration.
- Development-only threshold selection.
- Feature interactions.
- Robustness augmentation.
- Appropriate ensemble methods.

Use Optuna or equivalent optimization only when justified.

Apply bounded search budgets.

Use nested cross-validation to separate model selection from
performance estimation.

Apply patient grouping, temporal splitting and site-based
splitting where applicable.

Fit all preprocessing exclusively inside training partitions.

Prevent resampling leakage.

Do not apply SMOTE before splitting.

Do not tune original frozen thresholds and then report the
modified estimator as the unchanged original.

Any threshold modification creates a separately versioned
candidate.

Preserve locked original acceptance policies.

Use reproducible seeds and record all selected configurations.

============================================================
WORKSTREAM 4 — RESOLVE EIGHT NUMERICALLY BLOCKED MODELS
============================================================

Identify the exact eight numerically blocked models.

For each establish:

- Missing evaluation requirements.
- Missing labels.
- Missing clinical outcomes.
- Missing features.
- Missing reference standards.
- Missing patient linkage.
- Missing training provenance.
- Unavailable evaluation datasets.
- Invalid training targets.
- Technical incompatibility.
- Licensing or authorization restrictions.

Implement every feasible engineering correction.

Build endpoint-specific evaluators.

Acquire compatible authorized public evidence where available.

Do not classify inherently invalid prediction targets as
validated merely because software execution succeeds.

Provide an actionable recovery plan for every remaining blocker.

============================================================
WORKSTREAM 5 — PHASE 3: TECHNICAL MODEL COMPATIBILITY
============================================================

Investigate all three remaining technical blockers.

Pay particular attention to medication models 12, 13 and 14.

Verify:

- Input schema.
- Training class definitions.
- Label encoder ordering.
- predict_proba class alignment.
- Missing trained classes.
- Probability normalization.
- Invalid outputs.
- Missing artifact handling.
- Unsupported inputs.
- Inference adapter correctness.

Preserve verified corrected adapters separately.

Resolve all engineering defects that can be corrected without
inventing missing training classes or rewriting historical
training evidence.

For medication interaction prediction require:

- Verified medication identity.
- Actual concurrent exposure.
- Exposure intervals.
- Appropriate severity reference.
- Documented outcome criteria.

For treatment outcome prediction require:

- Verified treatment.
- Baseline measurements.
- Follow-up.
- Adjudicated outcomes.
- Censoring information.

Do not train replacements on fabricated clinical labels.

Maintain HTTP 503 withholding for incomplete prediction bundles.

Report original technical status separately from adapter status.

============================================================
WORKSTREAM 6 — PHASE 8: MEDICAL IMAGING RECOVERY
============================================================

Review all existing imaging models.

Prioritize models 16 and 25.

Review the previous pneumonia robustness experiment:

- Unmodified control accuracy: 93.64%.
- Black-border control accuracy: 76.34%.
- Black-border candidate accuracy: 93.13%.
- False positives reduced from 93 to 14.
- Unmodified missed positives increased from 10 to 12.

Reproduce relevant findings where possible.

Investigate:

- Border shortcuts.
- Hospital-specific image characteristics.
- Text markers.
- Acquisition equipment shortcuts.
- Anatomical coverage.
- Image orientation.
- Contrast normalization.
- Gamma variation.
- Compression robustness.
- Image resolution sensitivity.
- Lung-region preprocessing.
- Patient age compatibility.
- Distribution shift.

Develop improved candidates where justified.

Use paired image-level and patient-level comparisons as
appropriate.

Do not optimize exclusively for aggregate accuracy.

Investigate sensitivity preservation and false-positive burden.

Prepare the complete offline VinDr-PCXR evaluation workflow.

Implement:

- DICOM quality checks.
- Photometric interpretation.
- Pixel representation verification.
- Orientation verification.
- Image normalization.
- Artifact verification.
- Reference outcome mapping.
- Patient grouping validation.
- Duplicate screening.
- Partition validation.
- Batch inference.
- GPU memory monitoring.
- Safe CPU fallback.
- Aggregate-only reporting.

Do not treat an absent annotation as an explicit negative
without supporting reference documentation.

Do not recover removed patient identities.

Keep confirmation outcomes unopened until eligibility is
established.

============================================================
WORKSTREAM 7 — PHASE 9: ECG PERFORMANCE AND RELIABILITY
============================================================

Review the current ECG results.

Previous development comparison:

Original CNN:

- Accuracy: 84.04%.
- Sensitivity: 83.69%.
- Specificity: 84.32%.
- AUROC: 0.9149.
- False negatives: 106.
- False positives: 125.

Equal-weight ensemble:

- Accuracy: 83.21%.
- Sensitivity: 85.08%.
- Specificity: 81.68%.
- AUROC: 0.9217.
- False negatives: 97.
- False positives: 146.

Investigate why the ensemble improved AUROC while reducing
classification accuracy.

Evaluate:

- Calibration.
- Development-only operating points.
- Lead contribution.
- aVR dependence.
- Signal quality.
- Sampling-rate conversion.
- Waveform clipping.
- Baseline drift.
- Signal noise.
- Missing leads.
- Subject-level separation.
- Individual model error correlation.
- Abstention coverage.

Consider stacking or weighted ensembles only with strictly
out-of-fold training predictions.

Do not perform repeated selection using the existing external
engineering records.

Investigate training manifest recovery.

Investigate compatible physician-reviewed reference outcomes.

Keep rhythm classification separate from broader cardiac
diagnostic endpoints.

Report performance by supported label where appropriate.

Maintain automated ECG diagnosis withholding.

============================================================
WORKSTREAM 8 — PHASE 10: TABULAR MODEL RECOVERY
============================================================

CKD:

- Assess diagnostic laboratory leakage.
- Examine missingness-only performance.
- Investigate measurement availability.
- Compare reduced-feature candidates.
- Investigate external-cohort compatibility.
- Validate probability calibration.

Diabetes:

- Investigate sensitivity limitations.
- Evaluate clinically meaningful feature availability.
- Investigate glucose and insulin dependencies.
- Compare class weighting and calibration.
- Examine subgroup performance.

Heart disease:

- Investigate site-specific performance.
- Evaluate population shift.
- Compare calibration approaches.
- Investigate feature interactions.
- Assess cross-site robustness where valid.

Liver disease:

- Investigate inadequate specificity.
- Evaluate feature quality.
- Analyze label imbalance.
- Investigate feature transformations.
- Evaluate class-specific tradeoffs.

For all tabular models:

- Check duplicate patients and duplicate records.
- Fit imputation within folds.
- Examine threshold sensitivity.
- Report precision-recall characteristics.
- Analyze calibration.
- Compare simpler baselines.
- Report uncertainty.

Do not claim clinically predictive performance from exposed
development datasets.

============================================================
WORKSTREAM 9 — PHASE 10: SEPSIS AND STROKE
============================================================

SEPSIS

Investigate the previously observed alert delay.

Previous findings:

- Single-hour policy: 994 false alerts.
- Two-hour persistence: 891 false alerts.
- Positive stays detected: 12/15 for both.
- Eleven of twelve jointly detected stays experienced delay.
- Median delay: approximately one hour.

Evaluate:

- Clinical onset-relative lead time.
- Early detection.
- Late detection.
- Missed deterioration.
- False alerts per patient-day.
- Alert cooldown.
- Alert persistence.
- Time-dependent performance.
- Calibration over time.
- Missing measurement patterns.
- Temporal leakage.

Do not accept an alert policy based solely on fewer alerts.

STROKE

Investigate under-60 subgroup failures.

Separate:

- Previous stroke status classification.
- Current stroke classification.
- Future incident stroke prediction.

Analyze:

- Dataset imbalance.
- Threshold sensitivity.
- Probability calibration.
- Missing features.
- Age-based dependencies.
- Subgroup performance.
- Label validity.
- Longitudinal outcome availability.

Do not generate prospective stroke outcomes artificially.

Do not claim future stroke risk prediction without appropriate
longitudinal evidence.

============================================================
WORKSTREAM 10 — PHASE 11: EXTERNAL DATASET DISCOVERY
============================================================

Conduct a systematic search for genuinely new compatible
medical datasets.

Prioritize authoritative and original sources.

Investigate:

- PhysioNet.
- MIMIC-IV.
- MIMIC-IV-ECG.
- eICU.
- VinDr-PCXR.
- CheXpert.
- NIH.
- NHANES.
- UCI.
- OpenML.
- Suitable longitudinal cohort repositories.
- Academic hospital research repositories.
- Appropriate disease-specific public datasets.

For every candidate record:

- Dataset name.
- Official URL.
- Version.
- Access requirements.
- License.
- Collection institution.
- Population.
- Collection dates.
- Sample size.
- Positive and negative counts where available.
- Feature schema.
- Endpoint definition.
- Reference standard.
- Patient grouping.
- Previous exposure.
- Training overlap risk.
- Compatible model IDs.
- Required transformations.
- Eligibility decision.
- Remaining permissions.

Investigate feature compatibility before acquiring large
datasets.

Download and process genuinely open, authorized datasets
where permitted.

Do not access restricted data in AI-assisted sessions.

Do not repeat previously completed public dataset matching
unless new evidence justifies it.

Create a ranked acquisition plan covering all 28 models.

============================================================
WORKSTREAM 11 — PHASE 12: INDEPENDENT VALIDATION
============================================================

Primary evaluation candidates:

Models 2, 5, 8, 16, 22 and 24.

Initially target independent evaluation of 3–5 representative
models when suitable evidence exists.

Continue with every additional eligible model.

Before accessing confirmation outcomes freeze:

- Original artifact hash.
- Preprocessing.
- Threshold.
- Patient population.
- Feature mapping.
- Reference outcome definition.
- Inclusion criteria.
- Exclusion criteria.
- Sample-size requirements.
- Statistical methods.
- Acceptance rules.

Verify:

- Patient separation.
- Training population overlap.
- Duplicate records.
- Previous exposure.
- Clinical compatibility.
- Reference-label quality.
- Authorized processing environment.

Implement single-attempt confirmation recording.

Report:

- PASS.
- FAIL.
- BLOCKED.

Record the exact reason for each decision.

Do not replace a failed test cohort with another cohort simply
to obtain a favorable result.

Do not promote an improved development candidate without
appropriate independent evidence.

Retain all adverse historical evidence.

============================================================
WORKSTREAM 12 — PHASE 16: ADVANCED MULTIMODAL DIGITAL TWIN
============================================================

Review all existing digital twin functionality.

Preserve verified longitudinal features.

Complete the supported multimodal research architecture.

Integrate, where legitimately linked:

- Patient demographics.
- Laboratory measurements.
- Vital signs.
- Medication exposures.
- ECG measurements.
- Medical imaging.
- Historical observations.
- Research model outputs.

Implement:

- Patient identity verification using authorized linkage keys.
- Encounter verification.
- Timestamp alignment.
- Temporal validity.
- Unit harmonization.
- Missing modality handling.
- Modality availability indicators.
- Source provenance.
- Evidence freshness.
- Data-quality reporting.
- Unsupported inference states.
- Historical snapshot comparison.

Use synthetic patient-linked fixtures to demonstrate integration.

Do not merge unrelated disease datasets to create artificial
real patient records.

Do not present a synthetic integration demonstration as a
validated multimodal model.

Improve research scenario analysis.

Support:

- Baseline versus modified inputs.
- Clearly defined input ranges.
- Predicted score changes.
- Extrapolation warnings.
- Model limitations.
- Time-based evidence filtering.

Never claim causal treatment outcomes.

Improve the existing anatomical visualization.

Verify:

- Rotation.
- Zoom.
- Organ selection.
- Relevant evidence panels.
- Keyboard navigation.
- Responsive behavior.
- Accessible alternative.
- Performance on lower-powered devices.

Clearly identify generic illustrative anatomy.

============================================================
WORKSTREAM 13 — PHASE 17: COMPREHENSIVE EXPLAINABLE AI
============================================================

The existing implementation reportedly provides mainly
score-level explanations.

Expand this into genuine model-specific explainability.

For compatible tabular models:

- SHAP.
- Permutation importance.
- Local feature contribution.
- Global feature importance.
- Feature ablation.
- Dependence analysis where appropriate.

For compatible medical imaging models:

- Grad-CAM.
- Occlusion sensitivity.
- Regional attribution.
- Border influence analysis.
- Attribution stability tests.

For ECG models:

- Lead contribution.
- Temporal attribution.
- Signal masking.
- Integrated gradients where appropriate.
- Perturbation sensitivity.

For time-series models:

- Time-window contribution.
- Measurement importance.
- Missingness contribution.
- Alert explanation.

Verify explanations through:

- Appropriate baseline selection.
- Model compatibility.
- Stability testing.
- Perturbation testing.
- Sanity checks.
- Explanation failure handling.

Prevent explanations from exposing protected training records.

Do not fabricate feature contributions.

Do not substitute random heatmaps or generic percentages.

Do not present saliency maps as verified medical lesions.

Create an explanation availability matrix for all 28 models.

Display why an explanation is unavailable where methods
cannot be applied reliably.

Implement an interactive explainability interface.

============================================================
WORKSTREAM 14 — PHASE 19: COMPLETE PROFESSIONAL UI/UX
============================================================

Review every implemented application route.

Do not redesign only the evidence dashboard.

Audit and improve:

- Landing page.
- Authentication.
- Registration.
- Main dashboard.
- Patient management.
- Patient profile.
- Patient timeline.
- Patient history.
- Medical data entry.
- Digital twin.
- Anatomical visualization.
- Research model explorer.
- ECG viewer.
- Medical imaging viewer.
- Medication assessment.
- Model comparison.
- Explainability.
- Research evidence dashboard.
- Reports.
- Settings.
- Existing administration pages.

Create a unified professional design system.

Visual requirements:

- High-quality modern healthcare research interface.
- Consistent typography.
- Professional neutral, blue and teal palette.
- Clear information hierarchy.
- Consistent navigation.
- Balanced spacing.
- Responsive sidebar.
- Clear page titles.
- Meaningful visualizations.
- Consistent reusable components.
- Accessible forms.
- Professional tables.
- Useful empty states.
- Loading skeletons.
- Error recovery.
- Appropriate dark and light themes.
- Clear research-use indicators.

Avoid:

- Excessive gradients.
- Unnecessary animation.
- Decorative clutter.
- Fake statistics.
- Placeholder buttons.
- Unsupported medical claims.
- Horizontal overflow.
- Unreadable mobile cards.

Verify every meaningful action.

Ensure that all navigation links, forms, buttons, filters,
search controls and exports work.

Use synthetic fixtures for screenshots.

Capture before-and-after visual evidence.

============================================================
WORKSTREAM 15 — PHASE 22: ACCESSIBILITY AND RESPONSIVENESS
============================================================

Perform application-wide browser testing.

Required screen sizes:

- 320 × 568.
- 360 × 800.
- 390 × 844.
- 430 × 932.
- 768 × 1024.
- 1024 × 768.
- 1366 × 768.
- 1440 × 900.
- 1920 × 1080.

Use Playwright and appropriate accessibility automation.

Where compatible integrate axe-core.

Test:

- Keyboard-only navigation.
- Screen reader labels.
- Focus visibility.
- Focus order.
- Accessible dialogs.
- Semantic structure.
- Form validation.
- Contrast.
- Text resizing.
- Touch targets.
- Reduced motion.
- Chart accessibility.
- Long content.
- Table responsiveness.
- Modal overflow.
- Small mobile devices.
- Error messages.
- Loading states.
- Empty states.

Inspect screenshots visually.

Correct verified defects.

Evaluate applicable WCAG 2.2 AA requirements.

Distinguish automated checks from manual accessibility
verification.

Do not claim complete accessibility compliance without
sufficient supporting evidence.

============================================================
WORKSTREAM 16 — MODEL STATISTICS AND PROMOTION POLICY
============================================================

Create a unified comparison framework for original models
and candidates.

For each appropriate classification task report:

- Accuracy.
- Balanced accuracy.
- Precision.
- Recall.
- Sensitivity.
- Specificity.
- F1.
- Macro F1.
- AUROC.
- AUPRC.
- Brier score.
- Calibration slope.
- Calibration intercept.
- Confusion matrix.
- Prediction coverage.
- Abstention rate.
- Subgroup results.
- Positive and negative sample counts.
- Confidence intervals.

Use task-appropriate methods for regression, multilabel,
multiclass and time-dependent prediction.

Implement appropriate:

- Bootstrap confidence intervals.
- Patient-clustered analysis.
- Paired comparisons.
- McNemar tests.
- Paired AUROC comparisons.
- Multiple-comparison controls.
- Effect size reporting.
- Sensitivity analysis.

Do not assume statistical significance establishes
clinical importance.

For every candidate select an evidence-supported status:

- REJECTED
- DEVELOPMENT ONLY
- READY FOR CONFIRMATION
- INDEPENDENTLY EVALUATED
- APPROVED RESEARCH REPLACEMENT

Only approve replacements that satisfy the existing scientific
promotion policy.

No clinical promotion is authorized.

Maintain separate results for:

1. Frozen originals.
2. Corrected inference adapters.
3. Experimental candidates.
4. Independently confirmed candidates.

============================================================
WORKSTREAM 17 — GPU TRAINING AND COMPUTATIONAL EFFICIENCY
============================================================

Use the available RTX 4050 where appropriate.

Verify:

- GPU availability.
- CUDA compatibility.
- Available VRAM.
- Dependency versions.
- Reproducible training configuration.
- CPU fallback.
- GPU memory management.

Use appropriate:

- Small batch sizes.
- Gradient accumulation.
- Mixed precision when numerically suitable.
- Early stopping.
- Checkpointing.
- Best development checkpoint retention.
- Fixed seeds.
- Bounded search budgets.

Maintain strict evaluation precision where needed.

Investigate CPU/GPU decision differences.

Do not claim numerical equivalence without verification.

Avoid excessive GPU consumption when simpler models provide
equivalent performance.

Do not disrupt the active dataset download.

============================================================
WORKSTREAM 18 — SOFTWARE QUALITY AND SECURITY
============================================================

Execute all applicable verification suites.

Include:

- Backend unit tests.
- Frontend unit tests.
- API contract tests.
- Integration tests.
- PostgreSQL tests.
- Concurrent database tests.
- Browser E2E tests.
- Accessibility tests.
- Model inference regression tests.
- Statistical pipeline tests.
- Research evidence integrity checks.
- Authentication regression tests.
- Authorization checks.
- Restricted-data isolation tests.
- Database migrations.
- Backup and restoration using synthetic data.
- TypeScript checks.
- Production build.
- Dependency audits.
- Container verification.
- CPU/GPU reproducibility.

Investigate the 119 previously skipped backend tests.

Classify skipped tests by actual cause.

Install appropriate missing dependencies in isolated
environments where feasible.

Do not delete tests to improve pass counts.

Do not weaken assertions.

Improve:

- Error handling.
- Configuration management.
- Input validation.
- Sensitive logging safeguards.
- Model loading efficiency.
- Query efficiency.
- Inference latency.
- Application memory usage.

Measure actual before-and-after performance.

Preserve security and privacy safeguards.

============================================================
WORKSTREAM 19 — PHASE 32: FINAL QUALITY AUDIT
============================================================

Conduct a fresh internal audit covering the complete project.

Evaluate from the perspective of:

- Software engineering examiner.
- Machine learning engineer.
- Medical AI researcher.
- Biostatistician.
- UI/UX specialist.
- Security engineer.
- B.Tech project evaluator.
- IEEE conference reviewer.

Inspect:

- Application usability.
- Model validity.
- Dataset integrity.
- Evidence consistency.
- Research reproducibility.
- Statistical accuracy.
- Digital twin claims.
- Explainability correctness.
- Academic document quality.
- Reported limitations.
- Testing coverage.
- Repository professionalism.

Identify critical, high, medium and low severity issues.

Fix every feasible defect.

Repeat affected tests.

Do not present an AI-generated internal audit as independent
human, clinician or institutional review.

Prepare an external review checklist for remaining human
evaluation requirements.

Keep genuine external review requirements outstanding until
they are actually satisfied.

============================================================
WORKSTREAM 20 — UPDATE ACADEMIC DELIVERABLES
============================================================

Update the existing academic materials using verified V3.1
results.

Do not recreate everything without reviewing the current files.

IEEE manuscript:

- Preserve IEEE formatting.
- Target six to seven pages subject to conference rules.
- Maintain approximately 15–20 verified references.
- Improve the research contribution statement.
- Update experimental methodology.
- Update performance comparisons.
- Include genuine model failure analysis.
- Include explainability findings.
- Include representative independent validation if available.
- Include limitations and negative findings.
- Verify all citations, equations and numerical claims.
- Compile the updated PDF.
- Check tables, figures and page layout.

B.Tech report:

- Review the existing 13-page report.
- Identify incomplete academic sections.
- Expand meaningful implementation and research details.
- Include complete architecture diagrams.
- Include verified screenshots.
- Include testing and result analysis.
- Include model limitations.
- Include current digital twin functionality.

Follow the institution's actual requirements where available.

Do not add filler solely to increase page count.

Presentation:

- Update the existing editable presentation.
- Include improved application screenshots.
- Include updated model evaluation results.
- Include digital twin and explainability demonstrations.
- Include a transparent limitations slide.
- Verify all slides visually.

Viva preparation:

- Update the existing 100 questions.
- Add questions concerning V3.1 model recovery.
- Add difficult questions about independent validation.
- Explain why some models remain unavailable.
- Include statistically accurate answers.

Preserve earlier academic drafts where appropriate.

Do not submit or publish externally.

============================================================
