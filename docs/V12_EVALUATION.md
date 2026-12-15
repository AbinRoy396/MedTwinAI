# Experimental trend backtest

The release audit recomputed all 20 indicator-horizon rows from the fictional series using NumPy pair indices, a separate median fit and independent error aggregation. The sample counts, signed biases, absolute errors, root mean square errors and displayed coverage percentages agreed to report precision. The generator sets measurement time and recording time equal. This test does not establish performance with delayed or corrected real records.

Run `python scripts/evaluate_twin.py` from the repository root with the root and backend on PYTHONPATH. No database or real patient data is needed.

Twelve deterministic fictional profiles have 16 scheduled dates each, 30 days apart from 1 January 2024 to 26 March 2025. All ten indicators reuse the same artificial shapes with different scales. The generator adds periodic variation and a slope change. A fixed modular rule removes some observations. Values are arbitrary, with no intended physiological realism.

The rolling origins are scheduled dates 4 through 13 inclusive. Skip missing anchors or targets. Each cutoff is one second after the anchor. Both measurement and recording timestamps must precede it. Eligible series have three or more distinct observations across at least 60 days. Evaluate the unchanged median pairwise slope at 30 and 90 days against the exact later observation. LOCF carries the most recent eligible reading forward. There is no training or tuning, pooling of patient histories or imputation of missing targets.

Errors use the measurement unit. Bias is estimate minus target. MAE averages absolute errors and RMSE is the square root of mean squared error. Coverage is the fraction of targets inside the displayed bounds, endpoints included.

Missing observations 110/1920 (5.73%).

| Indicator | Days | N | MAE | RMSE | Bias | LOCF MAE | LOCF RMSE | LOCF bias | Band coverage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| egfr | 30 | 107 | 3.587 | 4.208 | -0.884 | 2.286 | 2.571 | -0.280 | 71.0% |
| egfr | 90 | 107 | 5.697 | 6.872 | -1.898 | 4.642 | 5.407 | -1.098 | 50.5% |
| glucose | 30 | 107 | 17.934 | 21.041 | -4.420 | 11.429 | 12.853 | -1.399 | 57.0% |
| glucose | 90 | 107 | 28.481 | 34.358 | -9.490 | 23.207 | 27.034 | -5.492 | 46.7% |
| hba1c | 30 | 107 | 0.449 | 0.527 | -0.111 | 0.286 | 0.321 | -0.035 | 59.8% |
| hba1c | 90 | 107 | 0.712 | 0.859 | -0.237 | 0.580 | 0.676 | -0.137 | 46.7% |
| blood_pressure_systolic | 30 | 107 | 5.381 | 6.313 | -1.326 | 3.429 | 3.856 | -0.420 | 74.8% |
| blood_pressure_systolic | 90 | 107 | 8.544 | 10.307 | -2.847 | 6.962 | 8.110 | -1.648 | 53.3% |
| ldl_cholesterol | 30 | 107 | 8.968 | 10.521 | -2.210 | 5.714 | 6.426 | -0.699 | 59.8% |
| ldl_cholesterol | 90 | 107 | 14.241 | 17.179 | -4.745 | 11.604 | 13.517 | -2.746 | 46.7% |
| alt | 30 | 107 | 35.870 | 42.084 | -8.840 | 22.857 | 25.706 | -2.798 | 55.1% |
| alt | 90 | 107 | 56.962 | 68.716 | -18.980 | 46.415 | 54.069 | -10.984 | 44.9% |
| ast | 30 | 107 | 35.870 | 42.084 | -8.840 | 22.857 | 25.706 | -2.798 | 55.1% |
| ast | 90 | 107 | 56.962 | 68.716 | -18.980 | 46.415 | 54.069 | -10.984 | 44.9% |
| bilirubin | 30 | 107 | 0.896 | 1.052 | -0.220 | 0.571 | 0.643 | -0.070 | 55.1% |
| bilirubin | 90 | 107 | 1.423 | 1.717 | -0.475 | 1.160 | 1.352 | -0.275 | 44.9% |
| oxygen_saturation | 30 | 107 | 1.794 | 2.105 | -0.443 | 1.143 | 1.285 | -0.140 | 59.8% |
| oxygen_saturation | 90 | 107 | 2.848 | 3.436 | -0.949 | 2.321 | 2.704 | -0.549 | 46.7% |
| respiratory_rate | 30 | 107 | 1.435 | 1.684 | -0.354 | 0.914 | 1.028 | -0.112 | 71.0% |
| respiratory_rate | 90 | 107 | 2.278 | 2.748 | -0.759 | 1.856 | 2.163 | -0.439 | 50.5% |


LOCF had lower MAE and RMSE at both horizons for all ten indicators. The historical trend did poorly at tracking turning points on these particular curves. Overlapping windows and repeated shapes make the 2,140 comparisons dependent. Coverage is descriptive. No confidence level, clinical accuracy, treatment effect or external validity can be inferred. A useful next step is a locked evaluation on separately governed longitudinal records with patient-disjoint development and evaluation sets.
