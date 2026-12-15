# Dataset cards and source inventory

Existing full cards remain in docs/dataset_cards. These update the evidence for this run. All historical benchmark labels describe cohort outcomes or status. Identifiers and verified timing were unavailable for the new public tabular runs.

| Cohort | Source and use | Material limitations |
|---|---|---|
| [Heart](../../docs/dataset_cards/heart_disease.md) | [UCI Heart Disease](https://archive.ics.uci.edu/dataset/45/heart+disease). Cleveland development and three geographically separate historical sites. | Target is angiographic disease status. Site missingness and prevalence vary. Sex codes are sparse in some strata. |
| [Diabetes](../../docs/dataset_cards/diabetes.md) | [OpenML 37](https://www.openml.org/d/37), 768 rows. Zeros converted to missing for glucose, blood pressure, skin thickness, insulin and BMI. | Historical cohort of adult women of Pima Indian heritage. Original redistribution conditions need review before publishing any dataset or checkpoint. |
| [CKD](../../docs/dataset_cards/ckd.md) | [UCI CKD](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease), 400 rows. | Diagnostic work-up and test ordering potentially encode the outcome. Historical case classification and absent measurement timing constrain applicability. |
| [Liver](../../docs/dataset_cards/liver_disease.md) | [UCI ILPD](https://archive.ics.uci.edu/dataset/225/ilpd+indian+liver+patient+dataset), 583 rows, 13 duplicate vectors removed. | Regional clinical chemistry cohort, imbalanced labels, fixed sex encoding. Clinical timing and independent confirmation remain open. |
| [Pneumonia](../../docs/dataset_cards/pneumonia.md) | [MedMNIST v2](https://www.nature.com/articles/s41597-022-01721-8), official pediatric split. | Exact and difference-hash results in the run JSON. Shared patient identity could not be adjudicated. |
| [Stroke](../../docs/dataset_cards/stroke_risk.md) | Synthetic demo and historical NHANES prior stroke status classification documented in docs/PHASE26_STROKE_TASK_VALIDITY.md. | Prior stroke status cannot establish future incident stroke risk. No appropriate incident cohort used. |
| [Sepsis](../../docs/dataset_cards/sepsis.md) | Synthetic demo and prior real-cohort research. [PhysioNet 2019](https://physionet.org/content/challenge-2019/1.0.0/) published training sets are CC BY 4.0 and contain patient-grouped hourly data. | Existing pre-onset evaluation had low precision and substantial false-alert burden. Sequestered challenge evaluation was not accessed. |

UCI and OpenML source pages are linked for terms. No patient rows, images, or new checkpoints were included. Research registry entries and licensed separately acquired datasets require individual redistribution checks.
