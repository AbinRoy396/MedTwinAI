# Digital-Twin Simulation Evaluation

## Defined target

Synthetic 12-hour systolic blood pressure under a fixed mean-reversion equation; horizon 12 hours. Simulator MAE/RMSE: 0.302/0.320. Persistence baseline MAE/RMSE: 16.087/18.951.

## Assumptions

- **mean_reversion_per_step:** 0.05
- **reference_systolic_bp:** 120.0
- **step_hours:** 1
- **stochastic_samples_per_start:** 500
- **seed:** 42
- **interventions:** None
- **synthetic_target_equation:** 120 + (initial - 120) * (0.95 ** 12)

- Initial 90: synthetic target 103.79, simulator mean 103.57, persistence 90.00.
- Initial 110: synthetic target 114.60, simulator mean 114.29, persistence 110.00.
- Initial 150: synthetic target 136.21, simulator mean 136.42, persistence 150.00.
- Initial 190: synthetic target 157.83, simulator mean 158.30, persistence 190.00.

Software consistency check against synthetic assumptions only; this does not evaluate clinical forecasting. The mean-reversion and noise terms are design assumptions, not estimated treatment effects or patient-specific physiology.
Regenerate with `python scripts/evaluate_medication_rules_and_simulation.py` from the repository root.
