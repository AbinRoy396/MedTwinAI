# V3.3 statistical analysis

Paired changes versus saved calibrated scores. 500 bootstrap draws by profile or respondent, conditional on fits. Exact discordance tests are exploratory. Bonferroni adjustment here covers four tabular decision tests only.

Study | AUROC interval | Delta interval | Adjusted p
--- | --- | --- | ---
ckd | 0.830 to 0.919 | -0.179 to -0.082 | 2.208e-11
diabetes | 0.802 to 0.867 | -0.022 to 0.009 | 1
liver | 0.672 to 0.783 | -0.023 to 0.040 | 1
stroke | 0.745 to 0.816 | 0.023 to 0.066 | 1.838e-214

Stroke ranking rose but probability error and decision accuracy worsened. Sepsis false alerts per day change interval −.229 to −.160 (5000 stay resamples). No earlier detection benefit. Feature removal and panel comparisons describe dependence, not causality. [Binned curves](../ai/evaluation/v33/curves.png) are descriptive. Full score AUROC and AP use individual predictions. No iterative neural training curves this cycle.
