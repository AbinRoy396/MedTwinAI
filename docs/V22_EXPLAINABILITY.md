# Sensitivity and uncertainty
[Image maps](../ai/evaluation/v22/image.json) average positive-logit Grad-CAM after normalizing each of 449 maps to unit mass. Tiles are row-major. [Waveform masks](../ai/evaluation/v22/ecg.json) follow stored lead order and consecutive 100-sample windows. Change is mean absolute probability difference. Masks may introduce unrealistic discontinuities. Neither modality establishes causal localization.

[Tabular permutations](../ai/evaluation/v22/development.json) measure fold-level Brier shifts in feature order. Correlated predictors can substitute for one another. See conditional intervals and calibration bins there. Simulation bands remain illustrative.
