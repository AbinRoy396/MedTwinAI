# V3.1 training register

The [protocol](V31_MASTER_SPECIFICATION.md) was committed at d5cdbe3. The [survey and alert plan](V31_SURVEY_LOCK.md) was committed at b74b574. No confirmation outcomes selected a model.

- [Tabular](../scripts/v31_study.py) uses the V2.5 training partitions and exclusions, grouped profile hashes or respondent identifiers, outer seed 230 and inner seed 231. Five outer fits per task use minimum leaf size 2 or 10. Each has two three-fold inner trials with 160 trees and seed 310. Missingness indicators and mean imputation are fitted inside folds. Only fold summaries are published.
- [Pediatric images](V31_IMAGING_RESEARCH.md) use the historical development fit for paired evaluation of a new input rule. No new image weights selected.
- [ECG](V31_ECG_RESEARCH.md) uses five CNN fits with eight epochs each and no architecture search. GPU training used PyTorch 2.14.1+cu130 on the RTX 4050 Laptop, 167,788,544 bytes peak allocated and 34.12 seconds measured in the training script. No CPU/GPU equivalence claim.
- [Sepsis and stroke](V31_SEPSIS_STROKE.md) keep the original scores or classifiers fixed. No prospective outcome fit.

No fold model is designated for service. [Candidate summaries](../ai/evaluation/v31/candidates) remain separate. No weights or per-person predictions were committed.
