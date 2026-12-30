# Adaptive forecast interval protocol

This synthetic development experiment investigates the previous Extra Trees undercoverage. A constant residual radius assumes errors have a similar scale across observation densities, noise levels and forecast patterns. The earlier training distributions also omitted the high-noise challenge. Compare fixed conformal intervals with residual scaling learned from an additional disjoint training partition.

Generate new profiles for point fitting (seed 921), residual-scale fitting (922), calibration (923) and evaluation (924). Stable, rising, falling, seasonal, step, sparse, outlier and high-noise profiles appear in all partitions. Heavy-tailed noise and abrupt phase changes form evaluation-only trajectory families. Every predictor receives observations through day zero. Reference persistence and Extra Trees use identical profiles. Residual-scale forests learn absolute errors on the separate scale partition. Estimate the conformal quantile from calibration profiles only. A lower scale floor of 0.5 avoids division by zero. For selective prediction, withhold profiles whose nearest development-neighbor distance exceeds the 99th percentile of calibration distances after training-only scaling.

Report every horizon and family, including coverage and interval score (alpha 0.10), width, calibration error relative to 0.90, median absolute error, MAE, RMSE, bias, abstention and availability. Compare point accuracy with persistence and interval utility using width and interval score. For selective results compare with persistence on the same retained evaluation rows. Preserve the requirement of at least 90% observed coverage and improved MAE at every horizon. Report family failures separately. No runtime promotion or clinical claims are authorized by these simulations.

## Results

Executed on 3,200 point-training, 1,600 scale-training, 1,600 calibration and 5,000 evaluation profiles with Python 3.12.10, NumPy 2.2.3 and scikit-learn 1.7.2. The prespecified code and protocol were committed at `3e242d4` before scoring. Reproduce in the existing development environment from the project root. Three synthetic contract tests passed.

```powershell
python -m scripts.v5_forecast_adaptive --out forecast-adaptive-replay.json
python -m pytest backend/tests/test_v5_forecast_adaptive.py -q
```

All-family selective Extra Trees results on retained profiles:

Days | Same-profile persistence MAE | Extra Trees MAE | Coverage | Width | Interval score | Availability
--- | --- | --- | --- | --- | --- | ---
7 | 1.722 | 1.339 | .874 | 4.993 | 9.256 | .837
30 | 2.846 | 1.521 | .885 | 6.638 | 10.172 | .837
60 | 3.874 | 1.648 | .871 | 7.096 | 10.474 | .837
90 | 3.954 | 1.602 | .875 | 6.853 | 9.742 | .837
180 | 4.960 | 1.742 | .863 | 6.991 | 11.271 | .837

Adaptive scaling improved high-noise coverage from 56.0% to 88.2% at seven days and from 68.2% to 93.6% at 30 days, with a corresponding increase in interval width. The 99th-percentile novelty check withheld all 500 heavy-tailed profiles, 55.2% of phase-shift profiles and 1.025% of development-family profiles. Among retained phase-shift profiles, coverage was poor (29.5% at seven days and 33.0% at 180 days). The model has no way to infer the unobserved change in future phase from past history alone.

The selective and nonselective Extra Trees variants reduced point error versus comparable persistence on every horizon but failed the overall and family-specific 90% coverage screens. Even in familiar trajectory families, 180-day selective coverage was 89.3%. No runtime change. The [aggregate report](../ai/evaluation/v5/forecast_adaptive.json) preserves the full results, including widths, median absolute error, RMSE, bias, interval score, coverage error and withheld counts for each horizon and family.
