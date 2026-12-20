# Decision before the V3 ECG analysis

Use saved V2.5 out-of-fold predictions only. Test whether a fixed equal-weight average can recover the plain network's missed cases without losing its specificity. Classify at .50. Compare both error counts, discrimination and calibration against the plain network on the same development subjects. No tuning, retraining or independent acceptance. Explain only the two score inputs using exact Shapley contributions against a neutral 0.50 reference. Never expose patient scores.
