# v1.6.1 Digital Twin forecasting validation

Forecasting components are deterministic trend/mean-reversion simulations, not trained models. `scripts/evaluate_twin.py` performs a time-ordered rolling-origin replay on 12 fictional profiles and 16 monthly observations per profile across 10 targets (eGFR plus nine registered indicators), at 30- and 90-day horizons. It evaluates 107 forecast targets per target/horizon (2,140 rows total). There are 110/1,920 intentionally missing synthetic observations (5.73%).

Missing observations 110/1920 (5.73%).

| Indicator | Days | N | Forecast MAE | Forecast RMSE | Forecast bias | LOCF MAE | LOCF RMSE | LOCF bias | Mean MAE | Mean RMSE | Mean bias | Trend MAE | Trend RMSE | Trend bias | Illustrative band coverage |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| egfr | 30 | 107 | 3.587 | 4.208 | -0.884 | 2.286 | 2.571 | -0.280 | 3.573 | 4.408 | -0.674 | 3.328 | 3.865 | -0.837 | 71.0% |
| egfr | 90 | 107 | 5.697 | 6.872 | -1.898 | 4.642 | 5.407 | -1.098 | 4.065 | 5.113 | -1.414 | 5.179 | 6.358 | -1.818 | 50.5% |
| glucose | 30 | 107 | 17.934 | 21.041 | -4.420 | 11.429 | 12.853 | -1.399 | 17.864 | 22.039 | -3.371 | 16.642 | 19.323 | -4.183 | 57.0% |
| glucose | 90 | 107 | 28.481 | 34.358 | -9.490 | 23.207 | 27.034 | -5.492 | 20.326 | 25.563 | -7.068 | 25.897 | 31.792 | -9.090 | 46.7% |
| hba1c | 30 | 107 | 0.449 | 0.527 | -0.111 | 0.286 | 0.321 | -0.035 | 0.447 | 0.551 | -0.084 | 0.416 | 0.483 | -0.105 | 59.8% |
| hba1c | 90 | 107 | 0.712 | 0.859 | -0.237 | 0.580 | 0.676 | -0.137 | 0.508 | 0.639 | -0.177 | 0.648 | 0.795 | -0.227 | 46.7% |
| blood_pressure_systolic | 30 | 107 | 5.381 | 6.313 | -1.326 | 3.429 | 3.856 | -0.420 | 5.359 | 6.612 | -1.011 | 4.993 | 5.797 | -1.255 | 74.8% |
| blood_pressure_systolic | 90 | 107 | 8.544 | 10.307 | -2.847 | 6.962 | 8.110 | -1.648 | 6.098 | 7.669 | -2.120 | 7.769 | 9.538 | -2.727 | 53.3% |
| ldl_cholesterol | 30 | 107 | 8.968 | 10.521 | -2.210 | 5.714 | 6.426 | -0.699 | 8.932 | 11.020 | -1.686 | 8.321 | 9.662 | -2.092 | 59.8% |
| ldl_cholesterol | 90 | 107 | 14.241 | 17.179 | -4.745 | 11.604 | 13.517 | -2.746 | 10.163 | 12.782 | -3.534 | 12.948 | 15.896 | -4.545 | 46.7% |
| alt | 30 | 107 | 35.870 | 42.084 | -8.840 | 22.857 | 25.706 | -2.798 | 35.729 | 44.078 | -6.742 | 33.284 | 38.647 | -8.367 | 55.1% |
| alt | 90 | 107 | 56.962 | 68.716 | -18.980 | 46.415 | 54.069 | -10.984 | 40.652 | 51.126 | -14.137 | 51.794 | 63.584 | -18.180 | 44.9% |
| ast | 30 | 107 | 35.870 | 42.084 | -8.840 | 22.857 | 25.706 | -2.798 | 35.729 | 44.078 | -6.742 | 33.284 | 38.647 | -8.367 | 55.1% |
| ast | 90 | 107 | 56.962 | 68.716 | -18.980 | 46.415 | 54.069 | -10.984 | 40.652 | 51.126 | -14.137 | 51.794 | 63.584 | -18.180 | 44.9% |
| bilirubin | 30 | 107 | 0.896 | 1.052 | -0.220 | 0.571 | 0.643 | -0.070 | 0.893 | 1.102 | -0.169 | 0.832 | 0.966 | -0.209 | 55.1% |
| bilirubin | 90 | 107 | 1.423 | 1.717 | -0.475 | 1.160 | 1.352 | -0.275 | 1.016 | 1.278 | -0.353 | 1.295 | 1.590 | -0.454 | 44.9% |
| oxygen_saturation | 30 | 107 | 1.794 | 2.105 | -0.443 | 1.143 | 1.285 | -0.140 | 1.786 | 2.204 | -0.337 | 1.664 | 1.932 | -0.418 | 59.8% |
| oxygen_saturation | 90 | 107 | 2.848 | 3.436 | -0.949 | 2.321 | 2.704 | -0.549 | 2.033 | 2.556 | -0.707 | 2.590 | 3.179 | -0.909 | 46.7% |
| respiratory_rate | 30 | 107 | 1.435 | 1.684 | -0.354 | 0.914 | 1.028 | -0.112 | 1.429 | 1.763 | -0.270 | 1.331 | 1.546 | -0.335 | 71.0% |
| respiratory_rate | 90 | 107 | 2.278 | 2.748 | -0.759 | 1.856 | 2.163 | -0.439 | 1.626 | 2.045 | -0.565 | 2.072 | 2.543 | -0.727 | 50.5% |

These synthetic results do not establish clinical validity. The illustrative band is not a calibrated prediction interval; coverage is descriptive only. No empirical clinical sequences or patient-level evaluation are available. Command: `PYTHONPATH=.;backend python scripts/evaluate_twin.py` (PowerShell: `$env:PYTHONPATH='.;backend'`).

See [baseline comparison plot](images/v161_twin_baseline_wins.svg) for the count of target/horizon cells where the configured forecast has lower MAE than each comparator.
