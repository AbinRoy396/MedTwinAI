# Dataset register and exposure review

Run from the repository root with the retained research cache.

    D:/MedTwinAI-v170/env/Scripts/python.exe -m scripts.v2_data
    python -m pytest backend/tests/test_v2_data.py -q --disable-warnings

Nine synthetic regression tests passed locally. [Catalog](../ai/evaluation/v2/data.json) binds previously examined sources to 85 historical JSON fingerprints, model-specific profile partitions and source hash groups. The [model contracts](../ai/evaluation/v170/replay.json) provide ordered features, labels and preprocessing. [Statistics](../ai/evaluation/v170/statistics.json) supply prevalence, counts and intervals. [Earlier source review](V169_INDEPENDENT_EVIDENCE.md) and [replication log](V170_MASTER_PROGRESS.md) retain access and missingness limitations. This index covers recorded panels. It cannot certify that every private cache, historical experiment or mirror is represented. Acquisition date, precise release, license, missingness, encounters and person counts are unknown where absent from the source records. Never use a file timestamp as proof of acquisition. Keep all source data and linkage private.

## Numerical qualifiers

All six have matching replay counts and historical decision digests on EXPOSED TEST partitions. None supplies patient linkage. Rechecked the applicable v167 numerical floors from retained predictions without refitting or repeating model execution. Reproduction commands for original inference are in the [v170 checkpoint](V170_MASTER_PROGRESS.md). Counts below refer to records, never inferred people.

Model | Source | TRAINING / VALIDATION / EXPOSED TEST | Specific recovery requirement
---|---|---|---
2 | [UCI 336](https://archive.ics.uci.edu/dataset/336/) | 300 / none / 100 | Recover keys for all 24 predictors and source coding. UCI 857 uses grouped measurements.
5 | [OpenML 37](https://www.openml.org/d/37) | 576 / none / 192 | Match pregnancy count, glucose, pressure, skin thickness, insulin, BMI, pedigree and age. Survey proxies lack the full panel.
8 | [UCI 45](https://archive.ics.uci.edu/dataset/45/) Cleveland and Hungarian | 303 / none / 293 | One duplicate test profile. Require seven matched predictors and comparable reference diagnosis. UCI 412 lacks equivalent inputs.
16 | [PneumoniaMNIST](https://medmnist.com/) | 4708 / 524 / 624 | Require child and study crosswalk and compatible pediatric imaging independent of the original archive.
22 | UCI 336 | 200 / 100 / 100 | Separate partition of the same renal source. Obtain a custodian exclusion manifest covering both development pipelines.
24 | UCI ILPD | 284 / 143 / 143 | Require linked cases with matched bilirubin fractions, enzymes, protein measures, demographics and adjudicated liver status.

## Integrity boundaries

The v15 sepsis and stroke digest is the SHA-256 of a shared inputs.json. Confirmed locally and excluded from source mirror groups. Other equal digests flag reuse or shared metadata for investigation. Different digests cannot exclude repackaging. Compare consistently tokenized patient, encounter and study keys and separately fingerprint normalized records, decoded waveforms and images. Missing keys return unknown. The manifest intake requires the same secure tokenization domain across sites. It cannot establish linkage quality or inspect consent.

For 16 earlier exact checks found 18 repeated training images, three repeated test images and eight training-validation intersections. A new exploratory scan screened 7 by 7 block means then tested every surviving pair at full resolution. No additional nonidentical right-side images had raw grayscale RMSE above zero and at most two in any cross-partition comparison. This conservative screen can miss transformed or cropped duplicates. It does not establish patient independence.

DEVELOPMENT includes the nested and GPU fits in [Table B](V170_CHALLENGERS.md). REPLICATION includes PTB-XL fold 10 and NHANES 2003-04, now exposed. INCOMPATIBLE sources and RESTRICTED access paths are recorded in [blockers](V2_BLOCKERS.md). No UNTOUCHED EXTERNAL CONFIRMATION was identified. No acquisition or redistribution of restricted material. Check release-specific terms before further reuse. A Kaggle or OpenML mirror does not reset permissions or exposure.
