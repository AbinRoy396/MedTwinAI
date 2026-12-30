# V3.3 data quality

UCI 857 contains 202 lines after its header. Exclude two metadata rows. The affected field duplicates all 200 labels (128 positive). Neither arm used it, stage, grf or class as predictors. Exact feature grouping gave 58 background and 189 panel profiles. Different grouping precludes paired inference across arms. High panel discrimination may reflect the workup that defined disease. No temporal clearance.

Original studies retain V3.2 partitions, training-only imputation and matched respondent and outcome arrays. Matching profiles across cardiac sites are excluded from training. Compact predictors can collapse distinct original profiles. No reliable cross-site patient reconciliation.
