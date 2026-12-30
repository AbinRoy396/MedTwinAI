# V4.0 digital twin

Twelve deterministic synthetic profiles. Require dated, available eGFR with compatible units, a current measurement and at least three dates. Keep the median daily increment at 25% weight. Compare only eligible rolling origins. No use of future observations. MAE in the order persistence, elapsed-time filter and shrunk increment.

Days | Eligible / possible | MAE | Paired trend change interval
---|---|---|---
30 | 137/160 | 2.295 / 2.662 / 2.336 | 0.003 to 0.077
60 | 127/149 | 3.935 / 3.847 / 4.234 | 0.221 to 0.360
90 | 116/138 | 4.716 / 4.238 / 5.216 | 0.413 to 0.577
180 | 83/107 | 3.415 / 3.725 / 4.015 | -0.161 to 1.294

Reject the increment model. Intervals resample whole profiles 5,000 times. [Bias and RMSE](../ai/evaluation/v37/forecast.json).
