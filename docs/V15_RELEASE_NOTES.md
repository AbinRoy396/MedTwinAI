# MedTwinAI v1.5.0 • proposed academic release

The new research lab compares two real-data statistical benchmarks on explicitly fictional inputs. Stroke models self-reported history in CDC NHANES 2015–16. Sepsis models a shifted ICU challenge flag transition in PhysioNet 2019. The models are L2 logistic regressions with training-only preprocessing and signed log-odds explanations.

**Limitations are material.** Stroke missed 10 of 46 reported histories and made 407 false-positive calls. The ICU model missed four of seven events and generated 237 false alerts. Neither is suitable for care. Both had lower raw accuracy than always predicting the majority. There is no prospective validation.

Apply migration 018 after a verified database backup. Refresh workspace grants, deploy the paired registry and JSON assets and rebuild the frontend. Access is denied until an operator provisions a dedicated synthetic chart. Rollback preserves the additive schema and historic models. Keep the v1.4 medication restrictions and offline ECG classifier unchanged.

[Setup](V15_REPRODUCIBILITY.md) · [Evidence](V15_INDEPENDENT_VALIDATION.md) · [Audit](V15_FINAL_AUDIT.md) · [Demo](V15_DEMO_SCRIPT.md)
