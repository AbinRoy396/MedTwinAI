# Dataset acquisition and provenance

## Table C. Recovered sources

The [acquisition manifest](../ai/evaluation/v21/acquisition.json) contains SHA-256, URLs, byte counts and row checks. Six archive, data and metadata files total under 250 KB. Reacquisition used archive CRC checks, OpenML transfer checksum and local SHA-256 pins. Compare row multisets including labels after trimming whitespace, folding case and normalizing decimal representations. A match detects reuse. No match cannot establish disjoint patients.

Source and terms | Models | Finding and decision
---|---|---
[UCI CKD 336](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease), public UCI attribution | 1,2,22 | Recovered RAR and ARFF. 397/400 rows match prior CSV. Three malformed rows had 26 fields instead of 25 and were excluded from matching. No row repairs, patient linkage or new panel.
[OpenML diabetes 37](https://www.openml.org/d/37), public metadata v1 | 4,5 | Exact 768-row ARFF hash match. No row ID in metadata. No independent pregnancies or pedigree measurements recovered.
[UCI Heart Disease 45](https://archive.ics.uci.edu/dataset/45/heart+disease), public UCI attribution | 8,9,19 | All four processed members matched local bytes. Archive warns of raw Cleveland corruption. Hungary has 294 raw records with 293 distinct first fields. No verified namespace shared across sources. The model 8 historical panel has 293 observations after preprocessing. Switzerland and VA are exposed.
[UCI ILPD 225](https://archive.ics.uci.edu/dataset/225/ilpd+indian+liver+patient+dataset), public UCI attribution | 10,11,24 | All 583 normalized rows match, including 13 repeat rows. Four missing cells. New binary fingerprint alone would misclassify exposure.
[UCI Early Stage Diabetes 529](https://archive.ics.uci.edu/dataset/529/early+stage+diabetes+risk+prediction+dataset), public UCI attribution | 23 | 520/520 matched with 269 repeated rows. No keys. Retain paired cutoff evidence as exposed only.
[Kermany et al. v2](https://data.mendeley.com/datasets/rscbjbr9sj/2), DOI metadata CC BY 4.0 | 16,25 | Original pediatric image source. Public file API returned an error payload, no study crosswalk recovered. Repackaged [MedMNIST](https://medmnist.com/) partitions remain exposed. Existing repeated images and checks are in the [V2 register](V2_DATASET_REGISTER.md).
[Raihan et al. Child Pneumonia v1](https://data.mendeley.com/datasets/3tx8xymdsv/1), DOI metadata CC BY 4.0 | 16,25 | Recovered [DataCite metadata](https://api.datacite.org/dois/10.17632/3tx8xymdsv.1). File requests returned HTTP 403. The 282 acquired mobile-phone photographs are below the prespecified support even before filtering. Controls, patient keys and adjudication unverified. No bypass or inference.

UCI source attribution and permitted uses follow each linked release record. OpenML public availability gives no authority to reidentify or redistribute. Keep local copies private. The DOI metadata describe licenses, not authorization to use identifiable data. Additional large archives were not fetched where terms, contracts or population failed screening.

## Other routes screened

- [UCI 857](https://archive.ics.uci.edu/dataset/857/) grouped kidney measurements and [UCI 412](https://archive.ics.uci.edu/dataset/412/) heart features fail prior unit or coverage checks. A [diabetic renal cohort](https://data.mendeley.com/datasets/hjkzgbxgv5/1) concerns progression and lifestyle. It cannot establish the 24-feature diagnostic contract. No independently keyed equivalent was verified on Zenodo, Figshare, Harvard Dataverse, OpenML or Kaggle. No blanket license assumption for search results.
- [NIH ChestX-ray14](https://nihcc.app.box.com/v/ChestXray-NIHCC), [RSNA](https://www.kaggle.com/c/rsna-pneumonia-detection-challenge/data), [PadChest](https://bimcv.cipf.es/bimcv-projects/padchest/padchest-dataset-research-use-agreement/) and [VinDr-CXR](https://physionet.org/content/vindr-cxr/1.0.0/) lack a verified equivalent pediatric endpoint. Challenge membership, institutional agreements or credentialing must be checked before any future retrieval. No agreements accepted.
- [PTB-XL](https://physionet.org/content/ptb-xl/1.0.3/) is exposed. [Georgia and CPSC](https://moody-challenge.physionet.org/2020/) and [Chapman](https://physionet.org/content/ecg-arrhythmia/1.0.0/) do not establish the five SCP superclass negatives. [CDC NHANES](https://wwwn.cdc.gov/nchs/nhanes/) history cannot establish incident stroke. No proxy labels used.
- [Remaining requests](V21_REMAINING_BLOCKERS.md) cover restricted and institutional sources. Storage and costs for unopened releases remain unknown. Size any approved extraction from the authorized file manifest before downloading.
