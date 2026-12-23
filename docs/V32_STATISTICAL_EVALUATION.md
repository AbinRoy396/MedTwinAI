# V3.2 statistical evaluation

See task JSON for confusion counts, AP, calibration and intervals. Bootstrap intervals use 500 draws for tabular studies. Paired AUROC changes use the same held-out subjects or profiles. McNemar compares discordant decisions and may understate uncertainty with repeated profiles. Holm adjustment covers six decision comparisons. All five tabular adjusted p values equal 1. ECG lost 125 and gained 69 correct decisions, adjusted p=.000424. AUROC difference about −.024 (95% interval −.034 to −.0126). These development analyses exclude training variance across new datasets.

Hourly sepsis smoothing at alpha .5 and threshold .094 with six-hour spacing reduced control alerts from 994 to 980. Both detected 12/15 positive stays. Two detections were later and one earlier. False alerts/day change interval [−.061,.0077] includes zero. No onset or lead-time benefit established. [Adjusted tests](../ai/evaluation/v32/holm.json).
