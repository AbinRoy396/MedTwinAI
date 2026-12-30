# V3.3 digital twin

Twelve synthetic eGFR profiles, rolling origins. Last five observations at most, minimum three dates spanning 30 days. Damping .6 per month. Require current measurement. No clinical forecast.

Days | Scored / possible | Persistence MAE | Trend MAE | Profile bootstrap delta interval
--- | --- | --- | --- | ---
30 | 137/160 | 2.295 | 2.709 | .328 to .495
90 | 116/138 | 4.716 | 5.724 | .891 to 1.110

Both horizons worsened. Reject. [RMSE and timings](../ai/evaluation/v33/twin.json).
