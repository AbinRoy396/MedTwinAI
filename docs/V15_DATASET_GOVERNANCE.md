# Source feasibility and governance

Use only public data for statistical analysis. Never attempt reidentification. Store all raw inputs, row keys, partitions and predictions outside Git. Publish aggregate reports and compact statistical parameters only. Research screens accept fictional scenarios only.

## Stroke

CDC/NCHS [NHANES 2015–16 medical conditions](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/MCQ_I.htm), [demographics](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/DEMO_I.htm), [body measures](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/BMX_I.htm) and [blood pressure questionnaire](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/BPQ_I.htm). Public XPT files under [NCHS data-use conditions](https://www.cdc.gov/nchs/policy/data-user-agreement.html). Use SEQN only for within-cycle joins and partitioning. No record linkage outside the survey. Cite NCHS, National Health and Nutrition Examination Survey, 2015–2016. Complex cross-sectional civilian noninstitutionalized survey. No sampling weights for this software experiment, no national estimates. Exclude the unverified reposted stroke CSV and the prior 2017–18 cycle. No verified independent stroke cohort selected.

## Sepsis

Reyna et al., [Early Prediction of Sepsis from Clinical Data, PhysioNet Challenge 2019 v1.0.0](https://physionet.org/content/challenge-2019/1.0.0/), training folders A and B. Use the provider-linked public bucket only. Observe CC BY 4.0 attribution on the landing page and [bundled ODbL](https://physionet.org/files/challenge-2019/1.0.0/LICENSE.txt) database terms. No raw or transformed database redistribution. Adaptations include sampling, landmark eligibility and summary features. Keep per-file SHA-256 in a private manifest. One published patient file is one grouping unit. Identity linkage across hospitals cannot be independently verified. Reject overlaps by file identifier and content. No use of hidden challenge evaluation data. MIMIC-IV and eICU require credentialed access and appropriate agreements. No authorization for those cohorts was established.

Protocol before training • Exclude the Phase 25 draw by replaying its sampling algorithm. Draw 2,400 new A files for development and 1,600 new B files for a locked hospital holdout. Hospital separation tests transport within the same challenge. No prospective validation or independent external replication.
