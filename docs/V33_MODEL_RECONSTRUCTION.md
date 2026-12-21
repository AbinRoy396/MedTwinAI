# V3.3 model reconstruction

Accuracy / sensitivity / specificity / AUROC / AP / Brier. A dash marks unavailable evidence. Related studies are development only. No eligible winner.

Study | Fields | Metrics | FP / FN | Seconds
--- | --- | --- | --- | ---
ckd | age, bp, htn, dm, cad | 0.777 / 0.807 / 0.726 / 0.873 / 0.942 / 0.136 | [23, 28] | 1.16
diabetes | age, glucose, bmi, diabetes_pedigree | 0.771 / 0.572 / 0.877 / 0.833 / 0.708 / 0.157 | [46, 86] | 1.3
liver | age, gender, total_bilirubin, direct_bilirubin, alkaline_phosphotase, sgpt, sgot, total_proteins, albumin, ag_ratio, enzyme_ratio, fraction, globulin | 0.715 / 0.912 / 0.242 / 0.729 / 0.873 / 0.182 | [72, 20] | 1.19
stroke | age, survey_sex, bmi, hypertension | 0.661 / 0.790 / 0.656 / 0.780 / 0.094 / 0.199 | [1088, 25] | 2.39
background | age, htn, dm, cad, bp (Diastolic) | 0.690 / 0.797 / 0.500 / 0.825 / 0.921 / 0.151 | [36, 26] | combined 0.2
panel | age, htn, dm, cad, bp (Diastolic), hemo, al, sc, sg | 0.965 / 0.969 / 0.958 / 0.998 / 0.999 / 0.037 | [3, 4] | combined 0.2

Logistic C=.25. Stroke uses four-knot quadratic age splines with balanced weights for prior status. Liver adds direct fraction and calculated globulin. Cardiac weights equalize training site totals. [Site results](V33_MODEL_RESULTS.md). Neither external linkage nor incident outcomes established.
