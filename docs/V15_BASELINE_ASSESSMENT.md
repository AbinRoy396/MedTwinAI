# Starting point • 15 December 2026

Local baseline regression from main before new tests or route registration, Python 3.12 with isolated PostgreSQL fixtures and demo mode, 679 passed, 0 failed, 30 skipped, 42 warnings. No historical artifacts or test records were used to fit the new models.

Verified main 95d23e5774d72c2a3d70202676f50de81142af9b includes merged medication PR 5. [Baseline CI](https://github.com/AbinRoy396/MedTwinAI/actions/runs/49606435386) passed. The latest published tag at inspection was v1.3.0.

ai/diseases/stroke_risk.py trains a synthetic forest using age, BMI, systolic pressure, smoking, diabetes, heart disease, exercise and family history. ai/diseases/sepsis.py uses age, temperature, pulse, respiratory rate, white count, oxygen saturation and sepsis history. The /predict/stroke-risk and /predict/sepsis handlers use SyntheticDemoResponse. Their value-based contributor lists cannot explain new statistical models. ai/models/registry.json identifies demonstrations and release_manifest.json records stroke_model.joblib and sepsis_model.joblib. No clinical evidence follows from those artifacts.

Older offline work exists. Phase 25 used NHANES 2017–18 and 2,400 PhysioNet files. Phase 26 reexamined pre-onset performance. Avoid reuse of those samples and metrics. Add separate, inert JSON coefficients and a research registry alongside existing governance. Preserve legacy serializers, workflows, v1.4 medication screens, offline ECG and illustrative trend projections. The existing workspace uses assigned reviewers, session revalidation, PostgreSQL transaction audit and research consent. A new timeline panel can use these with an additive migration after 017. Do not map routine chart values to survey responses or ICU timestamps.
