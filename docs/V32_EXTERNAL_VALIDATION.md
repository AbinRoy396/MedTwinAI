# V3.2 external validation

No new eligible cohort acquired. [ARIC](https://biolincc.nhlbi.nih.gov/studies/aric/) requires access review and incident outcome alignment. [MESA](https://biolincc.nhlbi.nih.gov/studies/mesa/) cannot substitute future events for angiographic disease. [UCI HCV](https://archive.ics.uci.edu/dataset/571/hcv%2Bdata%3BCategory%3BTo) has donor and hepatitis categories incompatible with ILPD. [Wearable glycemia](https://physionet.org/content/big-ideas-glycemic-wearable/1.1.0/) does not reproduce the Pima feature contract. [FDA spontaneous reports](https://www.fda.gov/media/124806/download?attachment=#page=14) cannot establish verified unexposed or event-free controls.

Held-out site AUROC on previously examined seven-field UCI cohorts was .828 Cleveland, .833 Hungary, .761 Switzerland and .698 VA. VA specificity was .392. Only eight Swiss negatives. Removing matching profiles cannot reconcile missing patient keys. [Site results](../ai/evaluation/v32/sites.json).

[Custodian instructions](V31_DATASET_RECOVERY.md) remain offline only. No restricted access. Before any confirmation, independently verify access and canonical patient linkage, freeze all hashes and call scripts.v32_lock.reserve with an externally protected ledger before reading outcomes. This helper cannot authenticate approvals or prevent ledger deletion by an administrator.
