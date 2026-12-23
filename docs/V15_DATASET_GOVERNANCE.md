# Source feasibility and governance

Acquisition verified all 4,004 inputs. Combined sorted-manifest SHA-256 is dbf7aa9397868bfd5c00ec435f7a791991068b84fd5a16cf379b0e3e3d0a207e. The private file list contains patient-file keys and is intentionally excluded. Credit [Reyna et al. and PhysioNet](https://doi.org/10.13026/v64v-d857). Source license file SHA-256 is bcdfcd4f31c790e30fb645dc36414907172405897adff329ad379eed85d12017.

| NCHS file | SHA-256 |
|---|---|
| DEMO_I.xpt | c9297c6c37ae8f78f29be9568fa2a03cf3b112616a39afee04030fc775a66a0d |
| MCQ_I.xpt | 8b2bd62f5bcd5820d6aac380e4bad233d22ecab42fcf4a3a9a023ffc6b9f4002 |
| BPQ_I.xpt | 7f7e51cd0497eb648f64eaafaf7ed07825d617c32b2cd6853ed249fce1143a38 |
| BMX_I.xpt | d31da84e14212b4e58e8340598a5b8e2144fac83333563e966eb1b332e4141d6 |

Use only public data for statistical analysis. Never attempt reidentification. Store all raw inputs, row keys, partitions and predictions outside Git. Publish aggregate reports and compact statistical parameters only. Research screens accept fictional scenarios only.

## Stroke

CDC/NCHS [NHANES 2015–16 medical conditions](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/MCQ_I.htm), [demographics](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/DEMO_I.htm), [body measures](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/BMX_I.htm) and [blood pressure questionnaire](https://wwwn.cdc.gov/Nchs/Data/Nhanes/Public/2015/DataFiles/BPQ_I.htm). Public XPT files under [NCHS data-use conditions](https://www.cdc.gov/nchs/policy/data-user-agreement.html). Use SEQN only for within-cycle joins and partitioning. No record linkage outside the survey. Cite NCHS, National Health and Nutrition Examination Survey, 2015–2016. Complex cross-sectional civilian noninstitutionalized survey. No sampling weights for this software experiment, no national estimates. Exclude the unverified reposted stroke CSV and the prior 2017–18 cycle. No verified independent stroke cohort selected.

## Sepsis

Reyna et al., [Early Prediction of Sepsis from Clinical Data, PhysioNet Challenge 2019 v1.0.0](https://physionet.org/content/challenge-2019/1.0.0/), training folders A and B. Use the provider-linked public bucket only. Observe CC BY 4.0 attribution on the landing page and [bundled ODbL](https://physionet.org/files/challenge-2019/1.0.0/LICENSE.txt) database terms. No raw or transformed database redistribution. Adaptations include sampling, landmark eligibility and summary features. Keep per-file SHA-256 in a private manifest. One published patient file is one grouping unit. Identity linkage across hospitals cannot be independently verified. Reject overlaps by file identifier and content. No use of hidden challenge evaluation data. MIMIC-IV and eICU require credentialed access and appropriate agreements. No authorization for those cohorts was established.

Protocol before training • Exclude the Phase 25 draw by replaying its sampling algorithm. Draw 2,400 new A files for development and 1,600 new B files for a locked hospital holdout. Hospital separation tests transport within the same challenge. No prospective validation or independent external replication.
