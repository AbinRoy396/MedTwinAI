# Remaining dependencies and action register

## Table E

For every row confirm lawful purpose, institutional review or documented exemption as applicable, permitted storage, linkage rights, retention terms and lack of prior exposure. No agreement was accepted, application sent or cost incurred. Costs and review times are unknown. Account access alone does not confer study approval. Use the [unsent request and endpoint supplements](V2_BLOCKERS.md).

Account and permission route | Source | IDs | Required evidence
---|---|---|---
Original study custodian or independent hospital. No repository login for public files. No standardized training established for an institutional crosswalk | [CKD](https://archive.ics.uci.edu/dataset/336/chronic+kidney+disease), [Pima](https://www.openml.org/d/37), [heart](https://archive.ics.uci.edu/dataset/45/heart+disease), [ILPD](https://archive.ics.uci.edu/dataset/225/ilpd+indian+liver+patient+dataset), [symptoms](https://archive.ics.uci.edu/dataset/529/early+stage+diabetes+risk+prediction+dataset) | 1,2,4,5,8-11,19,22-24 | Obtain independent source membership attestations, matched features, outcome review and new sites. Public downloads alone do not resolve these.
PhysioNet registered account and Restricted Health Data Use Agreement 1.5.0, follow release-specific requirements | [VinDr-PCXR 1.0.0](https://physionet.org/content/vindr-pcxr/1.0.0/) | 16,25 | Priority pediatric alternative. Check study keys, pneumonia versus normal reference, projection and population. Request original training exclusions from [Kermany source](https://data.mendeley.com/datasets/rscbjbr9sj/2) separately.
Stanford AIMI sign-in, research-use application, institutional affiliation and authorized agreement | [AIMI catalog](https://stanfordaimi.azurewebsites.net/) and [CheXpert](https://stanfordmlgroup.github.io/competitions/chexpert/) | 3 | Training images and independent seven-label cohort. The dev stub lacks traceable training history.
Training custodian and independent cardiology site, no extra account for open release | [PTB-XL](https://physionet.org/content/ptb-xl/1.0.3/) | 6,26 | Training ID exclusion manifest and compatible adjudicated SCP codes. Need separate sites beyond the exposed archive.
PhysioNet credentialing route below | [MIMIC-IV](https://physionet.org/content/mimiciv/3.1/), [ED](https://physionet.org/content/mimic-iv-ed/2.2/), [ECG](https://physionet.org/content/mimic-iv-ecg/1.0/), [CXR](https://physionet.org/content/mimic-cxr/2.1.0/) | 3,6,7,12-15,17,20,27 | Check patient and encounter intersections and actual observation times. The linked modules do not guarantee simultaneous modalities, SCP ontology, treatment response, adjudicated adverse events or all ten pneumonia fields.
PhysioNet credentialing and local multisite collaborators | [eICU](https://physionet.org/content/eicu-crd/2.0/) and [2019 challenge](https://physionet.org/content/challenge-2019/1.0.0/) | 12-15,17,20,27 | External ICU timing and exposure alternative. Challenge data already exposed. Require independent pharmacy chart review for exposure denominators, severity, response and censoring. Rule labels and spontaneous reports cannot replace these.
BioLINCC account and [study request](https://biolincc.nhlbi.nih.gov/faq/), submit protocol, ethics determination, investigator and institutional agreement documents as required | [ARIC](https://biolincc.nhlbi.nih.gov/studies/aric/) or [Framingham Offspring](https://biolincc.nhlbi.nih.gov/studies/framoffspring/) | 18 | Verify baseline stroke exclusion, incident outcome adjudication, censoring and predictor mapping. Confirm study-specific training requirements before requesting.
Independent survey or health system custodian | [NHANES](https://wwwn.cdc.gov/nchs/nhanes/) | 21,28 | No new cycle can repair an observed subgroup failure. Need a separately frozen historical-status candidate and a compatible external survey. Public files require no account. Respect data-use restrictions.

For credentialed PhysioNet files each investigator must register, request [credentialing](https://physionet.org/settings/profile/), submit required identity, affiliation and reference details, complete the [required CITI training](https://physionet.org/about/faqs/) including Data or Specimens Only where specified, upload the report, await approval and sign each applicable agreement. Verify terms separately for each module. Never attempt re-identification.

## Local handoff for every source

When local storage is permitted, use D:/MedTwinAI-v21/incoming/ID/manifest.json with the original ID as a decimal directory. If the DUA requires a secure enclave, run only inside the approved environment with its approved path. Map data privately to the [manifest contract](V21_DATASET_COMPATIBILITY.md) before any outcomes are opened. For example for model 16 run

    python -m scripts.v21_intake D:/MedTwinAI-v21/incoming/16/manifest.json

For all staged manifests from the repository root in PowerShell run

    Get-ChildItem D:/MedTwinAI-v21/incoming/*/manifest.json | ForEach-Object { python -m scripts.v21_intake $_.FullName }

No raw export, approval assertion or external communication follows a successful check. Unknown site schemas need a reviewed mapping before any inference. No raw-data loader for uninspected formats is claimed.
